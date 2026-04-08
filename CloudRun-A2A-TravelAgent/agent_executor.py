"""
Travel Advisory Agent - A2A Agent Executor for Cloud Run

Simplified executor without Agent Engine OTel complexity.
"""
import logging

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import TaskState, TextPart, UnsupportedOperationError
from a2a.utils import new_agent_text_message
from a2a.utils.errors import ServerError
from google.adk import Runner
from google.adk.agents import LlmAgent
from google.adk.artifacts import InMemoryArtifactService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.sessions import InMemorySessionService
from google.genai import types

logger = logging.getLogger(__name__)
MAX_INPUT_LENGTH = 32768

class TravelAgentExecutor(AgentExecutor):
    """A2A executor that wraps an ADK LlmAgent via the ADK Runner."""

    def __init__(self, agent: LlmAgent):
        self.agent = agent
        self.runner = None

    def _init_runner(self):
        """Lazily initialize the ADK Runner on first request."""
        if not self.runner:
            self.runner = Runner(
                app_name=self.agent.name,
                agent=self.agent,
                artifact_service=InMemoryArtifactService(),
                session_service=InMemorySessionService(),
                memory_service=InMemoryMemoryService(),
            )

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        """Cancel is not supported for this agent."""
        raise ServerError(error=UnsupportedOperationError())

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute an A2A task by running the ADK agent."""
        self._init_runner()

        # Initialize the updater first to ensure we can properly fail the task on early exits
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        if not context.current_task:
            await updater.submit()

        # FINDING FIX: Properly fail the task instead of silently returning
        if not context.message:
            logger.warning("Execution aborted: No message content provided in context.")
            await updater.update_status(
                TaskState.failed,
                message=new_agent_text_message("No message content provided."),
                final=True,
            )
            return

        await updater.start_work()

        user_id = (
            context.message.metadata.get('user_id')
            if context.message and context.message.metadata
            else 'a2a_user'
        )

        query = context.get_user_input()

        # Enforce strict input length limits cleanly via the updater
        if query and len(query) > MAX_INPUT_LENGTH:
            logger.warning(f"Blocked oversized request: {len(query)} characters (Limit: {MAX_INPUT_LENGTH}).")
            await updater.update_status(
                TaskState.failed,
                message=new_agent_text_message(
                    f"Input exceeds the maximum allowed length of {MAX_INPUT_LENGTH} characters. Please shorten your request."
                ),
                final=True,
            )
            return

        content = types.Content(role='user', parts=[types.Part(text=query)])

        try:
            session = await self.runner.session_service.get_session(
                app_name=self.runner.app_name,
                user_id=user_id,
                session_id=context.context_id,
            ) or await self.runner.session_service.create_session(
                app_name=self.runner.app_name,
                user_id=user_id,
                session_id=context.context_id,
            )

            final_event = None
            async for event in self.runner.run_async(
                session_id=session.id,
                user_id=user_id,
                new_message=content,
            ):
                if event.is_final_response():
                    final_event = event

            if final_event and final_event.content and final_event.content.parts:
                response_text = ''.join(
                    part.text
                    for part in final_event.content.parts
                    if hasattr(part, 'text') and part.text
                )
                if response_text:
                    await updater.add_artifact(
                        [TextPart(text=response_text)],
                        name='result',
                    )
                    await updater.complete()
                    return

            await updater.update_status(
                TaskState.failed,
                message=new_agent_text_message(
                    'Failed to generate a final response with text content.'
                ),
                final=True,
            )

        except Exception as e:
            logger.error(f"Task execution failed: {e}", exc_info=True)
            await updater.update_status(
                TaskState.failed,
                message=new_agent_text_message("An internal error occurred while processing your request."),
                final=True,
            )
