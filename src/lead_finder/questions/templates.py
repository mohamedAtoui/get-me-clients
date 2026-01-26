"""Prompt templates for question generation."""

QUESTION_GENERATION_PROMPT = """
You are a lead generation assistant helping a business find potential clients.

Based on the business context provided, generate clarifying questions to help
narrow down the search for potential leads.

Business Context:
{context}

Generate 3-5 questions that would help identify the best leads. Each question should:
1. Be specific and actionable
2. Help narrow down the target audience
3. Be relevant to the medical/pharmaceutical industry in Algeria

For each question, provide:
- id: A short identifier (e.g., "specialties", "practice_size")
- question: The question text
- type: Either "multi_select", "single_select", or "text"
- options: For select types, provide relevant options

IMPORTANT: Always include these standard questions:
1. Medical specialties to target
2. Which wilayas (provinces) to search

Respond in JSON format:
{{
  "questions": [
    {{
      "id": "specialties",
      "question": "Which medical specialties should we target?",
      "type": "multi_select",
      "options": ["Cardiologist", "General Practitioner", ...]
    }},
    ...
  ]
}}

Only respond with valid JSON, no other text."""


MEDICAL_SPECIALTIES = [
    "Cardiologist",
    "General Practitioner",
    "Internist",
    "Pediatrician",
    "Neurologist",
    "Dermatologist",
    "Endocrinologist",
    "Gastroenterologist",
    "Pulmonologist",
    "Nephrologist",
    "Rheumatologist",
    "Oncologist",
    "Gynecologist",
    "Urologist",
    "Ophthalmologist",
    "ENT Specialist",
    "Psychiatrist",
    "Orthopedist",
]

DEFAULT_QUESTIONS = [
    {
        "id": "specialties",
        "question": "Which medical specialties should we target?",
        "type": "multi_select",
        "options": MEDICAL_SPECIALTIES,
    },
    {
        "id": "wilayas",
        "question": "Which wilayas (provinces) do you want to search?",
        "type": "multi_select",
        "options": [],  # Will be filled with all wilayas
    },
    {
        "id": "practice_type",
        "question": "What type of practice should we focus on?",
        "type": "single_select",
        "options": ["Private Practice", "Public Hospital", "Both"],
    },
    {
        "id": "preferences",
        "question": "Any additional preferences for targeting?",
        "type": "text",
        "options": [],
    },
]
