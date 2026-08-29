"USE FOR TEST & DEBUGGING ONLY. DO NOT USE IN PRODUCTION."

from pathlib import Path
import sys
from pprint import pprint

# Ensure project root is on sys.path (mimic python -m scripts.run_pipeline behavior)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from src.backend.rag_core import retrieve_context
except Exception as e:
    print("Import error:", e)
    raise

try:
    res = retrieve_context('Sinh viên bị buộc thôi học trong những trường hợp nào?')
    print('Retrieved', len(res), 'contexts')
    pprint(res[:3])
except Exception as e:
    print('Error during retrieve_context:', e)
    raise
