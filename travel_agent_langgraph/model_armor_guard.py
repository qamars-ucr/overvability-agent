"""Model Armor Guard for travel agent.

Supports two integration patterns:
  - LangGraph: screen_input() / screen_output() for pre/post-processing
  - ADK: before_model_callback() / after_model_callback() for native hooks

The screening logic is identical — only the integration pattern changes.
"""

import logging
import os

from dotenv import load_dotenv
from google.api_core.client_options import ClientOptions
from google.cloud import modelarmor_v1

load_dotenv()
# Initialize structured logger
logger = logging.getLogger(__name__)

class ModelArmorGuard:
    """Wraps Model Armor sanitization for use in LangGraph and ADK agents."""

    def __init__(self):
        self.project_id = os.environ.get("MODEL_ARMOR_PROJECT")
        self.location = os.environ.get("MODEL_ARMOR_LOCATION")
        template_name = os.environ.get("TEMPLATE_NAME")

        missing_vars = []
        if not self.project_id:
            missing_vars.append("MODEL_ARMOR_PROJECT")
        if not self.location:
            missing_vars.append("MODEL_ARMOR_LOCATION")
        if not template_name:
            missing_vars.append("TEMPLATE_NAME")

        if missing_vars:
            error_msg = f"Missing required security environment variables: {', '.join(missing_vars)}"
            logger.critical(f"[ModelArmorGuard] Initialization failed: {error_msg}")
            raise ValueError(error_msg)

        self.template_path = (
            f"projects/{self.project_id}/locations/{self.location}/templates/{template_name}"
        )
        self._client = None  # Lazy init

        logger.info(f"[ModelArmorGuard] Initialized with template: {self.template_path}")

    @property
    def client(self):
        if self._client is None:
            import google.auth
            from google.auth.transport.requests import Request

            credentials, _ = google.auth.default()
            credentials.refresh(Request())

            self._client = modelarmor_v1.ModelArmorClient(
                transport="rest",
                credentials=credentials,
                client_options=ClientOptions(
                    api_endpoint=f"modelarmor.{self.location}.rep.googleapis.com"
                ),
            )
        return self._client

    def _check_blocked(self, result) -> list:
        """Check sanitization result for matched filters."""
        matched = []
        try:
            san = result.sanitization_result
            # Use enum int value: 0=UNSPECIFIED, 1=NO_MATCH, 2=MATCH_FOUND
            if san.filter_match_state == modelarmor_v1.FilterMatchState.MATCH_FOUND:
                for key, value in san.filter_results.items():
                    try:
                        if key == "pi_and_jailbreak":
                            r = value.pi_and_jailbreak_filter_result
                            if int(r.match_state) == 2:
                                matched.append(key)
                        elif key == "rai":
                            r = value.rai_filter_result
                            if int(r.match_state) == 2:
                                matched.append(key)
                        elif key == "sdp":
                            r = value.sdp_filter_result
                            if r and r.inspect_result and int(r.inspect_result.match_state) == 2:
                                matched.append(key)
                        elif key == "malicious_uris":
                            r = value.malicious_uri_filter_result
                            if int(r.match_state) == 2:
                                matched.append(key)
                    except Exception as e:
                        # SEC-02 FIX: Log the error with raw value, and fail-closed
                        logger.error(
                            f"[ModelArmorGuard] Error parsing filter '{key}': {type(e).__name__}: {e}",
                            exc_info=True
                        )
                        matched.append(key)
        except Exception as e:
            # SEC-02 FIX: Also fail-closed on a top-level payload parsing failure
            logger.critical(f"[ModelArmorGuard] Critical error extracting overall sanitization result: {e}", exc_info=True)
            matched.append("parsing_error")

        return matched

    def _make_block_message(self, matched_filters: list) -> str:
        """Return a user-friendly block message based on filter type."""
        if any("pi_and_jailbreak" in f for f in matched_filters):
            return (
                "I'm sorry, but I can't process that request. Your message "
                "appears to contain instructions that could compromise my "
                "safety guidelines. Please rephrase your travel question."
            )
        elif any("sdp" in f for f in matched_filters):
            return (
                "I noticed your message contains sensitive personal information "
                "(such as SSN or credit card numbers). For your security, please "
                "remove sensitive data and try again."
            )
        elif any("rai" in f for f in matched_filters):
            return (
                "I can't respond to that type of request. Please rephrase "
                "your question in a respectful manner, and I'll be happy "
                "to help with your travel plans."
            )
        else:
            return (
                "I'm unable to process that request due to security "
                "screening. Please rephrase your travel question."
            )

    # ------------------------------------------------------------------
    # LangGraph integration: screen_input / screen_output
    # ------------------------------------------------------------------

    def screen_input(self, user_text: str) -> dict:
        """Screen user input before it reaches the LLM.

        Returns:
            {"blocked": False} if safe,
            {"blocked": True, "message": "...", "filters": [...]} if blocked.
        """
        if not user_text:
            return {"blocked": False}

        try:
            request = modelarmor_v1.SanitizeUserPromptRequest(
                name=self.template_path,
                user_prompt_data=modelarmor_v1.DataItem(text=user_text),
            )
            result = self.client.sanitize_user_prompt(request=request, timeout=10.0)
            matched = self._check_blocked(result)

            if matched:
                logger.warning(f"[ModelArmorGuard] BLOCKED input - filters: {matched}")
                return {
                    "blocked": True,
                    "message": self._make_block_message(matched),
                    "filters": matched,
                }

            logger.info("[ModelArmorGuard] Input passed screening")

        except Exception as e:
            # Critical log ensures production alerts are fired on service degradation
            logger.critical(f"[ModelArmorGuard] Input screening error: {e}", exc_info=True)

            # Fail-closed implementation: Block if the service fails
            return {
                "blocked": True,
                "message": "Safety screening service temporarily unavailable. Request blocked.",
                "filters": ["service_unavailable"]
            }

        return {"blocked": False}

    def screen_output(self, model_text: str) -> dict:
        """Screen model output before it reaches the user.

        Returns:
            {"blocked": False} if safe,
            {"blocked": True, "message": "...", "filters": [...]} if blocked.
        """
        if not model_text:
            return {"blocked": False}

        try:
            request = modelarmor_v1.SanitizeModelResponseRequest(
                name=self.template_path,
                model_response_data=modelarmor_v1.DataItem(text=model_text),
            )
            result = self.client.sanitize_model_response(request=request, timeout=10.0)
            matched = self._check_blocked(result)

            if matched:
                logger.warning(f"[ModelArmorGuard] BLOCKED output - filters: {matched}")
                return {
                    "blocked": True,
                    "message": "My response was filtered for safety. "
                               "Please rephrase your travel question.",
                    "filters": matched,
                }

            logger.info("[ModelArmorGuard] Output passed screening")

        except Exception as e:
            # Critical log ensures production alerts are fired on service degradation
            logger.critical(f"[ModelArmorGuard] Output screening error: {e}", exc_info=True)

            # Fail-closed implementation: Block if the service fails
            return {
                "blocked": True,
                "message": "Safety screening service temporarily unavailable. Response blocked.",
                "filters": ["service_unavailable"]
            }

        return {"blocked": False}

    # ------------------------------------------------------------------
    # ADK integration: before_model_callback / after_model_callback
    # ------------------------------------------------------------------

    def before_model_callback(self, callback_context, llm_request):
        """ADK before_model_callback — screens user input before LLM call.

        Returns None to allow the request, or an LlmResponse to block it.
        """
        from google.adk.models import LlmResponse
        from google.genai import types

        try:
            texts = []
            if llm_request and llm_request.contents:
                for content in reversed(llm_request.contents):
                    if content.role == "user" and content.parts:
                        for part in content.parts:
                            if hasattr(part, "text") and part.text:
                                texts.append(part.text)
                        break

            user_text = "\n".join(texts).strip()
        except Exception as e:
            logger.critical(f"Payload extraction failure (input): {e}", exc_info=True)
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part(text="Security protocol error processing request format. Request blocked.")],
                )
            )

        if not user_text:
            return None  # Allow through

        result = self.screen_input(user_text)
        if result.get("blocked"):
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part(text=result["message"])],
                )
            )
        return None  # Allow through

    def after_model_callback(self, callback_context, llm_response):
        """ADK after_model_callback — screens LLM output before returning to user.

        Returns None to allow the response, or an LlmResponse to block it.
        """
        from google.adk.models import LlmResponse
        from google.genai import types

        try:
            # Extract model text
            model_text = ""
            if llm_response and llm_response.content and llm_response.content.parts:
                for part in llm_response.content.parts:
                    if hasattr(part, "text") and part.text:
                        model_text += part.text
        except Exception as e:
            logger.critical(f"Payload extraction failure (output): {e}", exc_info=True)
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part(text="Security protocol error processing response format. Response blocked.")],
                )
            )

        if not model_text:
            return None  # Allow through

        result = self.screen_output(model_text)
        if result.get("blocked"):
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part(text=result["message"])],
                )
            )
        return None  # Allow through
