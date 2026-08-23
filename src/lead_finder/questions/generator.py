"""AI-powered question generation using DeepSeek."""

import json
from typing import Any

from openai import OpenAI

from ..config import get_settings
from ..data.algeria_wilayas import get_all_wilayas, get_major_wilayas
from ..models import BusinessContext
from .templates import DEFAULT_QUESTIONS, QUESTION_GENERATION_PROMPT


class QuestionGenerator:
    """Generate clarifying questions using AI."""

    def __init__(self):
        settings = get_settings()
        self.model = settings.deepseek_model
        self._client: OpenAI | None = None

    @property
    def client(self) -> OpenAI:
        """Built on first use.

        Constructing OpenAI() with an empty api_key raises, so building it in
        __init__ meant a deployment without a DeepSeek key crashed at start-up
        instead of falling back to the default questions.
        """
        if self._client is None:
            settings = get_settings()
            self._client = OpenAI(
                api_key=settings.deepseek_api_key,
                base_url=settings.deepseek_base_url,
            )
        return self._client

    async def generate(self, context: BusinessContext) -> list[dict[str, Any]]:
        """Generate questions based on business context.

        Args:
            context: Business context from user

        Returns:
            List of question objects
        """
        # If no API key, return default questions
        settings = get_settings()
        if not settings.deepseek_api_key:
            return self._get_default_questions()

        try:
            return await self._generate_with_ai(context)
        except Exception as e:
            print(f"Error generating questions with AI: {e}")
            return self._get_default_questions()

    async def _generate_with_ai(self, context: BusinessContext) -> list[dict[str, Any]]:
        """Generate questions using DeepSeek API."""
        prompt = QUESTION_GENERATION_PROMPT.format(context=context.to_prompt_context())

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )

        # Parse response
        response_text = response.choices[0].message.content
        try:
            data = json.loads(response_text)
            questions = data.get("questions", [])

            # Ensure we have required questions with correct IDs
            questions = self._ensure_required_questions(questions)

            return questions

        except json.JSONDecodeError:
            return self._get_default_questions()

    def _ensure_required_questions(self, questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Ensure required questions exist with correct IDs and options."""
        # Check for wilayas question (might have different ID from AI)
        wilayas_ids = {"wilayas", "locations", "regions", "provinces", "cities", "areas"}
        has_wilayas = False
        has_specialties = False

        for q in questions:
            q_id = q.get("id", "").lower()
            # Normalize wilayas question
            if q_id in wilayas_ids or "wilaya" in q_id or "location" in q_id or "region" in q_id:
                q["id"] = "wilayas"  # Normalize to expected ID
                q["options"] = get_all_wilayas()
                q["default"] = get_major_wilayas()
                has_wilayas = True
            # Check for specialties
            elif q_id in {"specialties", "specialty", "doctors", "medical_specialties"}:
                q["id"] = "specialties"  # Normalize to expected ID
                has_specialties = True

        # Add missing required questions
        if not has_wilayas:
            questions.append({
                "id": "wilayas",
                "question": "Which wilayas (provinces) do you want to search?",
                "type": "multi_select",
                "options": get_all_wilayas(),
                "default": get_major_wilayas(),
            })

        if not has_specialties:
            from .templates import MEDICAL_SPECIALTIES
            questions.insert(0, {
                "id": "specialties",
                "question": "Which medical specialties should we target?",
                "type": "multi_select",
                "options": MEDICAL_SPECIALTIES,
            })

        return questions

    def _get_default_questions(self) -> list[dict[str, Any]]:
        """Get default questions with wilayas populated."""
        questions = []
        for q in DEFAULT_QUESTIONS:
            question = q.copy()
            if question["id"] == "wilayas":
                question["options"] = get_all_wilayas()
                question["default"] = get_major_wilayas()
            questions.append(question)
        return questions

    def generate_sync(self, context: BusinessContext) -> list[dict[str, Any]]:
        """Synchronous version for Streamlit compatibility."""
        import asyncio

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        return loop.run_until_complete(self.generate(context))
