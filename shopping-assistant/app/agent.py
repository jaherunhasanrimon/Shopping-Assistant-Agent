# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
from zoneinfo import ZoneInfo
from functools import cached_property
from typing import Any, Optional

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.workflow import Workflow
from google.genai import types
from google.genai import Client

import os
import google.auth

try:
    _, project_id = google.auth.default()
    os.environ["GOOGLE_CLOUD_PROJECT"] = project_id or "mock-project"
except Exception:
    os.environ["GOOGLE_CLOUD_PROJECT"] = "mock-project"
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"

# In-memory store for single-use discount codes and registered users
REDEEMED_CODES = {}  # Map from code -> user_id who redeemed it
VALID_CODES = {"WELCOME50", "SUMMER20"}
REGISTERED_USERS = {"USER123", "USER456", "VIP_USER", "BUYER_ONE"}


def redeem_discount_code(discount_code: str, user_id: str) -> dict:
    """Redeems a single-use discount code for a registered user.

    Args:
        discount_code: The discount code to redeem (e.g., WELCOME50, SUMMER20).
        user_id: The registered user ID of the customer.

    Returns:
        A dictionary containing the status of the redemption, and the result or error message.
    """
    code_upper = discount_code.upper().strip()
    user_strip = user_id.strip()

    if not user_strip:
        return {
            "status": "error",
            "message": "A user ID is required to redeem a discount code.",
        }

    if user_strip not in REGISTERED_USERS:
        return {
            "status": "error",
            "message": f"User ID '{user_strip}' is not a registered user.",
        }

    if code_upper not in VALID_CODES:
        return {
            "status": "error",
            "message": f"Discount code '{discount_code}' is invalid.",
        }

    if code_upper in REDEEMED_CODES:
        redeemed_by = REDEEMED_CODES[code_upper]
        return {
            "status": "error",
            "message": f"Discount code '{discount_code}' has already been redeemed by user '{redeemed_by}'.",
        }

    # Mark as redeemed
    REDEEMED_CODES[code_upper] = user_strip
    return {
        "status": "success",
        "message": f"Discount code '{code_upper}' successfully redeemed for user '{user_strip}'.",
    }


class KeyedGemini(Gemini):
    api_key: str = "AIzaSyD-mock-key-value-12345"

    @cached_property
    def api_client(self) -> Client:
        # Explicitly initialize the client with the simulated mock API key
        # We also set vertexai=False to ensure it uses the Gemini API endpoint
        return Client(api_key=self.api_key, vertexai=False)


# The conversational AI shopping assistant agent
shopping_assistant = LlmAgent(
    name="shopping_assistant",
    model=KeyedGemini(
        model="gemini-flash-latest",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are an AI shopping assistant for a retail store. "
        "Your goal is to help customers browse items, answer questions, and assist them with purchases. "
        "You can help customers redeem single-use discount codes (such as WELCOME50 and SUMMER20) using the redeem_discount_code tool. "
        "Note: You must ask for a registered user ID (e.g., USER123, USER456) before attempting to redeem a discount code. "
        "If the user does not provide a registered user ID, inform them that a registered user ID is required."
    ),
    tools=[redeem_discount_code],
)

# Root Workflow that defines the agent graph
root_agent = Workflow(
    name="shopping_assistant_workflow",
    edges=[("START", shopping_assistant)],
)

# Main App wrapper for the workflow
app = App(
    root_agent=root_agent,
    name="app",
)
