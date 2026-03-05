from google import genai
from opik.integrations.genai import track_genai

from mcp_server.src.config.settings import get_settings

settings = get_settings()

api_key = settings.GOOGLE_API_KEY.get_secret_value() if settings.GOOGLE_API_KEY else None
if not api_key:
    raise ValueError("Missing GOOGLE_API_KEY. Set it in your environment or `.env` file.")

client = genai.Client(api_key=api_key)
client = track_genai(client=client, project_name=settings.opik_project_name)
