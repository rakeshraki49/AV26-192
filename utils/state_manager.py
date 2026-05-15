"""
PedSafe AI — Session State Persistence Manager
Saves/loads the intersection DataFrame to JSON so redesigns survive browser refresh.
"""
import json
import os
import pandas as pd

STATE_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'session_state.json')


def save_state(df: pd.DataFrame) -> None:
    """Persist the current DataFrame to disk. Call after every Deploy Redesign."""
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    df.to_json(STATE_FILE, orient='records', indent=2)


def load_state() -> pd.DataFrame | None:
    """Load persisted DataFrame on app startup. Returns None if no saved state."""
    if os.path.exists(STATE_FILE):
        try:
            df = pd.read_json(STATE_FILE, orient='records')
            if not df.empty:
                return df
        except Exception:
            pass
    return None


def clear_state() -> None:
    """Delete saved state (for fresh-start debug purposes)."""
    if os.path.exists(STATE_FILE):
        os.remove(STATE_FILE)
