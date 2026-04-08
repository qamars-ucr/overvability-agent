"""Model Armor Guard for travel_agent_v2."""

import logging
import os

from dotenv import load_dotenv
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.api_core.client_options import ClientOptions
from google.cloud import modelarmor_v1
from google.genai import types

load_dotenv()
# Initialize structured logger
logger = logging.getLogger(__name__)

class ModelArmorGuard:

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
        self._client = None  # Created lazily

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

    def _extract_user_text(self, llm_request: LlmRequest) -> str:
        """Extracts and concatenates ALL text parts from the latest user message."""
        texts = []
        if llm_request and llm_request.contents:
            for content in reversed(llm_request.contents):
                if content.role == "user" and content.parts:
                    for part in content.parts:
                        if hasattr(part, "text") and part.text:
                            texts.append(part.text)
                    break  # Stop after getting all parts of the most recent user message
        return "\n".join(texts).strip()

    def _extract_model_text(self, llm_response: LlmResponse) -> str:
        """Extracts and concatenates ALL text parts from the model response."""
        texts = []
        if llm_response and llm_response.content and llm_response.content.parts:
            for part in llm_response.content.parts:
                if hasattr(part, "text") and part.text:
                    texts.append(part.text)
        return "\n".join(texts).strip()

    def _check_blocked(self, result) -> list:
        matched = []
        try:
            san = result.sanitization_result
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
                        logger.error(
                            f"[ModelArmorGuard] Error parsing filter '{key}': {type(e).__name__}: {e}",
                            exc_info=True
                        )
                        matched.append(key)
        except Exception as e:
            logger.critical(f"[ModelArmorGuard] Critical error extracting overall sanitization result: {e}", exc_info=True)
            matched.append("parsing_error")

        return matched

    def _make_block_message(self, matched_filters: list) -> str:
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

    async def before_model_callback(
        self, callback_context: CallbackContext, llm_request: LlmRequest
    ):
        # SEC-07 FIX: Handle extraction failures explicitly and fail-closed
        try:
            user_text = self._extract_user_text(llm_request)
        except Exception as e:
            logger.critical(f"[ModelArmorGuard] Payload extraction failure (input): {e}", exc_info=True)
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part.from_text(
                        text="Security protocol error processing request format. Request blocked."
                    )],
                )
            )

        # Legitimate lack of text (e.g., function calling, image-only prompt)
        if not user_text:
            return None

        try:
            request = modelarmor_v1.SanitizeUserPromptRequest(
                name=self.template_path,
                user_prompt_data=modelarmor_v1.DataItem(text=user_text),
            )
            # REL-03 FIX: Timeout implementation
            result = self.client.sanitize_user_prompt(request=request, timeout=10.0)
            matched = self._check_blocked(result)

            if matched:
                logger.warning(f"[ModelArmorGuard] BLOCKED input - filters: {matched}")
                return LlmResponse(
                    content=types.Content(
                        role="model",
                        parts=[types.Part.from_text(
                            text=self._make_block_message(matched)
                        )],
                    )
                )

            logger.info("[ModelArmorGuard] Input passed screening")

        except Exception as e:
            logger.critical(f"[ModelArmorGuard] Input screening error: {e}", exc_info=True)
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part.from_text(
                        text="Safety screening service temporarily unavailable. Request blocked."
                    )],
                )
            )

        return None

    async def after_model_callback(
        self, callback_context: CallbackContext, llm_response: LlmResponse
    ):
        # SEC-07 FIX: Handle extraction failures explicitly and fail-closed
        try:
            model_text = self._extract_model_text(llm_response)
        except Exception as e:
            logger.critical(f"[ModelArmorGuard] Payload extraction failure (output): {e}", exc_info=True)
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part.from_text(
                        text="Security protocol error processing response format. Response blocked."
                    )],
                )
            )

        # Legitimate lack of text (e.g., function call execution)
        if not model_text:
            return None

        try:
            request = modelarmor_v1.SanitizeModelResponseRequest(
                name=self.template_path,
                model_response_data=modelarmor_v1.DataItem(text=model_text),
            )
            # REL-03 FIX: Timeout implementation
            result = self.client.sanitize_model_response(request=request, timeout=10.0)
            matched = self._check_blocked(result)

            if matched:
                logger.warning(f"[ModelArmorGuard] BLOCKED output - filters: {matched}")
                return LlmResponse(
                    content=types.Content(
                        role="model",
                        parts=[types.Part.from_text(
                            text="My response was filtered for safety. "
                            "Please rephrase your travel question."
                        )],
                    )
                )

            logger.info("[ModelArmorGuard] Output passed screening")

        except Exception as e:
            logger.critical(f"[ModelArmorGuard] Output screening error: {e}", exc_info=True)
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part.from_text(
                        text="Safety screening service temporarily unavailable. Response blocked."
                    )],
                )
            )

        return None
