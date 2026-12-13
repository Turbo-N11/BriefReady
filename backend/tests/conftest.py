import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["XAI_API_KEY"] = ""  # tests never call the real API unless they patch it
