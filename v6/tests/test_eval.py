"""Run the eval set with pytest.

    pytest tests                       # with Gemini (needs GOOGLE_API_KEY)
    HELPDESK_OFFLINE=1 pytest tests    # with the scripted models, no API key

The same eval set also runs with `adk eval` (see the README).
"""

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google.adk.evaluation.agent_evaluator import AgentEvaluator
from google.adk.evaluation.eval_config import EvalConfig
from google.adk.evaluation.eval_set import EvalSet

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))  # so that `helpdesk` and `scripted_models` import

from helpdesk.agent import app  # noqa: E402

load_dotenv(HERE.parent / "helpdesk" / ".env")


def test_helpdesk_eval_set():
    if os.getenv("HELPDESK_OFFLINE") == "1":
        from scripted_models import use_scripted_models

        use_scripted_models(app.root_agent)
    eval_set = EvalSet.model_validate_json((HERE / "helpdesk.evalset.json").read_text())
    eval_config = EvalConfig.model_validate_json((HERE / "test_config.json").read_text())
    # Fails the test if any case scores below a threshold in test_config.json.
    asyncio.run(AgentEvaluator.evaluate_eval_set(
        agent_module=app, eval_set=eval_set, eval_config=eval_config, num_runs=1
    ))
