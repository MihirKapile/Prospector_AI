import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

# # By default, write feedback logs to a location outside the app workspace
# # to avoid Streamlit's file-watcher triggering a full app reload when the
# # file is updated. Override by setting the FEEDBACK_LOG_PATH environment var
# # to a path you prefer (absolute path recommended).
# env_path = os.environ.get("FEEDBACK_LOG_PATH")
# if env_path:
#     FEEDBACK_LOG_PATH = Path(env_path)
# else:
#     # Use system temp directory by default
#     FEEDBACK_LOG_PATH = Path(tempfile.gettempdir()) / "ease_feedback_log.json"


# def record_feedback(row, vote, reason, goal_type):
#     """Append a feedback entry to the feedback log.

#     Writes are performed atomically (write to a temp file then replace) to
#     minimize the chance of corruption. Default path is outside the project
#     to avoid Streamlit detecting file changes and reloading the app.
#     """
#     feedback_entry = {
#         "company": row.get("Company Name") or row.get("company_name") or "",
#         "vote": 1 if (isinstance(vote, str) and "Upvote" in vote) else (1 if vote == 1 else 0),
#         "reason": reason or "",
#         "goal_type": goal_type,
#         "timestamp": datetime.utcnow().isoformat()
#     }

#     # Ensure parent dir exists
#     try:
#         FEEDBACK_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
#     except Exception:
#         # If we cannot create parent (unlikely for temp dir), ignore and try to write
#         pass

#     # Read existing data
#     data = []
#     if FEEDBACK_LOG_PATH.exists():
#         try:
#             with FEEDBACK_LOG_PATH.open("r", encoding="utf-8") as f:
#                 data = json.load(f)
#         except Exception:
#             # If file is corrupt or unreadable, start fresh
#             data = []

#     data.append(feedback_entry)

#     # Atomic write: write to a temp file then replace
#     try:
#         tmp_path = FEEDBACK_LOG_PATH.with_suffix(".tmp")
#         with tmp_path.open("w", encoding="utf-8") as f:
#             json.dump(data, f, indent=2)
#         tmp_path.replace(FEEDBACK_LOG_PATH)
#     except Exception:
#         # Fallback to direct write if atomic replace fails
#         FEEDBACK_LOG_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

FEEDBACK_LOG_PATH = "src/feedback.json"

def record_feedback_llm(judge_feedback):
    """
    Saves the LLM judge feedback to a JSON file.
    Overwrites previous feedback for now (can append later if needed).
    """
    try:
        with open(FEEDBACK_LOG_PATH, "w") as f:
            json.dump(judge_feedback, f, indent=2)
        print(f"LLM feedback saved to {FEEDBACK_LOG_PATH}")
    except Exception as e:
        print(f"Failed to save LLM feedback: {e}")