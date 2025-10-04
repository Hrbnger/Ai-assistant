from dotenv import load_dotenv
import os
import logging

from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions
from livekit.plugins import (
    noise_cancellation,
)
from livekit.plugins import google
from prompts import AGENT_INSTRUCTIONS, SESSION_INSTRUCTIONS, fallback_response

load_dotenv()

class Assistant(Agent):
    def __init__(self) -> None:
        # Use the persona instructions (string) from prompts.py
        # SESSION_INSTRUCTIONS is a dict (runtime settings). The persona text
        # is AGENT_INSTRUCTIONS and should be supplied to the Agent as a string.
        # Only pass the instruction text to the Agent here. The realtime
        # LLM/audio model is provided when creating the AgentSession so we
        # avoid sending unsupported kwargs into Agent.__init__.
        super().__init__(instructions=AGENT_INSTRUCTIONS)


async def entrypoint(ctx: agents.JobContext):
    # Connect the job context early so the worker registers as ready. Also
    # validate critical environment variables and warn if missing.
    await ctx.connect()

    if not os.getenv("LIVEKIT_URL") or not os.getenv("LIVEKIT_API_KEY") or not os.getenv("LIVEKIT_API_SECRET"):
        logging.warning("LIVEKIT_* environment variables are not all set; worker may fail to connect.")

    # Create the realtime session without explicitly requesting a voice.
    # Requesting an unsupported voice (Close code 1007) causes Gemini Live to
    # immediately close the websocket. Let the model choose a supported voice.
    session = AgentSession(llm=google.beta.realtime.RealtimeModel())

    try:
        await session.start(
            room=ctx.room,
            agent=Assistant(),
            room_input_options=RoomInputOptions(
                # For telephony applications, use `BVCTelephony` instead for best results
                video_enabled=True,
                noise_cancellation=noise_cancellation.BVC(),
            ),
        )

        try:
            initial_instructions = fallback_response("greet the user and offer your assistance")
        except Exception:
            initial_instructions = "Greet the user and offer your assistance. You should start by speaking in English."

        # SESSION_INSTRUCTIONS is a dict of runtime settings; use the persona
        # text (AGENT_INSTRUCTIONS) as the assistant's instruction string.
        combined_instructions = AGENT_INSTRUCTIONS.strip() + "\n\n" + initial_instructions

        await session.generate_reply(instructions=combined_instructions)
    except Exception as e:
        # Catch runtime errors from Gemini realtime (including voice-related 1007)
        logging.exception("Realtime session or generation failed: %s", e)
        # As a safe fallback, fall back to a simple text response using the
        # fallback_response helper so the worker doesn't crash.
        try:
            fallback = fallback_response(initial_instructions if 'initial_instructions' in locals() else "hello")
            print("Fallback assistant reply:", fallback)
        except Exception:
            print("Realtime generation failed and fallback also failed. See logs.")


if __name__ == "__main__":
    # Validate required LiveKit env vars before starting the worker. If the
    # credentials are missing or clearly incorrect, fail fast with a helpful
    # message instead of letting the livekit client spin with repeated retries.
    import sys

    missing = [k for k in ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET") if not os.getenv(k)]
    if missing:
        print("Missing required environment variables:", ", ".join(missing))
        print("Set them in .env or the environment before running the worker.")
        sys.exit(1)

    # Quick preflight: convert wss:// to https:// and do a lightweight GET to
    # surface obvious 401/403 issues early instead of letting the worker loop.
    livekit_url = os.getenv("LIVEKIT_URL")
    if livekit_url and livekit_url.startswith("wss://"):
        import requests

        http_url = "https://" + livekit_url[len("wss://"):]
        try:
            resp = requests.get(http_url, timeout=3)
            if resp.status_code == 401:
                print("LiveKit server returned 401 Unauthorized. Check LIVEKIT_API_KEY / LIVEKIT_API_SECRET.")
                sys.exit(1)
            if resp.status_code >= 400:
                print(f"LiveKit server returned {resp.status_code}; check LIVEKIT_URL and network connectivity.")
                sys.exit(1)
        except Exception as e:
            print("Could not reach LiveKit server preflight check:", e)
            sys.exit(1)

    try:
        agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
    except Exception as e:
        # Surface a concise error to the terminal instead of raw stack-trace
        logging.exception("Worker failed to start: %s", e)
        print("Worker failed to start. See logs above for details.")
        sys.exit(1)
    
    