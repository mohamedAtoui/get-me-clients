"""Lead Finder - Single page Streamlit app with embedded backend."""

import asyncio
from typing import Any

import streamlit as st
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path for imports
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent / "src"))

from lead_finder.config import get_settings  # noqa: E402
from lead_finder.core import LeadFinderOrchestrator  # noqa: E402
from lead_finder.data.algeria_wilayas import ALGERIA_WILAYAS  # noqa: E402
from lead_finder.models import BusinessContext  # noqa: E402
from lead_finder.models.search_criteria import SearchCriteria  # noqa: E402
from lead_finder.questions.generator import QuestionGenerator  # noqa: E402
from lead_finder.questions.templates import MEDICAL_SPECIALTIES  # noqa: E402

st.set_page_config(
    page_title="Lead Finder",
    layout="wide",
)

# Get password - try Streamlit secrets first, then settings
def get_app_password():
    """Get password from Streamlit secrets or settings."""
    try:
        if hasattr(st, "secrets") and "APP_PASSWORD" in st.secrets:
            return st.secrets["APP_PASSWORD"]
    except Exception:
        pass
    return get_settings().app_password

APP_PASSWORD = get_app_password()


def check_password() -> bool:
    """Check if user has entered correct password."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if st.session_state.authenticated:
        return True

    st.title("Lead Finder")
    st.subheader("Login Required")

    with st.form("login_form"):
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", type="primary")

        if submitted:
            if password == APP_PASSWORD:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Incorrect password")

    return False


def init_session_state():
    """Initialize session state variables."""
    if "step" not in st.session_state:
        st.session_state.step = 1
    if "context" not in st.session_state:
        st.session_state.context = {}
    if "questions" not in st.session_state:
        st.session_state.questions = []
    if "answers" not in st.session_state:
        st.session_state.answers = {}
    if "leads" not in st.session_state:
        st.session_state.leads = []
    if "orchestrator" not in st.session_state:
        st.session_state.orchestrator = LeadFinderOrchestrator()
    if "question_generator" not in st.session_state:
        st.session_state.question_generator = QuestionGenerator()


def reset_flow():
    """Reset the flow to start over."""
    st.session_state.step = 1
    st.session_state.context = {}
    st.session_state.questions = []
    st.session_state.answers = {}
    st.session_state.leads = []
    st.session_state.pop("search_id", None)


def get_default_questions() -> list[dict]:
    """Get default questions with wilayas populated."""
    wilaya_names = ALGERIA_WILAYAS  # Already a list of strings
    return [
        {
            "id": "specialties",
            "question": "Which medical specialties should we target?",
            "type": "multi_select",
            "options": MEDICAL_SPECIALTIES,
            "default": MEDICAL_SPECIALTIES[:3],
        },
        {
            "id": "wilayas",
            "question": "Which wilayas (provinces) do you want to search?",
            "type": "multi_select",
            "options": wilaya_names,
            "default": wilaya_names[:5],
        },
        {
            "id": "practice_type",
            "question": "What type of practice should we focus on?",
            "type": "single_select",
            "options": ["Private Practice", "Public Hospital", "Both"],
            "default": "Both",
        },
    ]


def step1_initial_input():
    """Step 1: Collect initial business context."""
    st.header("Step 1: Tell us about your business")

    with st.form("context_form"):
        product = st.text_area(
            "What do you sell?",
            placeholder="e.g., Cardiovascular medications, medical equipment...",
        )

        target = st.text_area(
            "Who are your ideal clients?",
            placeholder="e.g., Doctors who prescribe heart medications...",
        )

        submitted = st.form_submit_button("Continue", type="primary")

        if submitted:
            if not product or not target:
                st.error("Please fill in both fields.")
                return

            st.session_state.context = {
                "product": product,
                "target": target,
                "location": "Algeria",
            }

            with st.spinner("Generating questions..."):
                try:
                    # Try AI-generated questions first
                    generator = st.session_state.question_generator
                    questions = asyncio.run(
                        generator.generate(
                            BusinessContext(
                                product=product,
                                target=target,
                                location="Algeria",
                            )
                        )
                    )
                    st.session_state.questions = questions
                except Exception:
                    # Fall back to default questions
                    st.session_state.questions = get_default_questions()

                st.session_state.step = 2
                st.rerun()


def step2_clarifying_questions():
    """Step 2: Collect answers to clarifying questions."""
    st.header("Step 2: Help us narrow down")

    if st.button("Back"):
        st.session_state.step = 1
        st.rerun()

    with st.form("questions_form"):
        answers: dict[str, Any] = {}

        for question in st.session_state.questions:
            q_id = question.get("id")
            q_text = question.get("question")
            q_type = question.get("type")
            options = question.get("options", [])
            default = question.get("default", [])

            st.subheader(q_text)

            if q_type == "multi_select":
                if q_id == "wilayas" and len(options) > 10:
                    st.caption("Select the wilayas you want to search:")
                selected = st.multiselect(
                    f"Select {q_id}",
                    options=options,
                    default=default if default else (options[:5] if options else []),
                    label_visibility="collapsed",
                )
                answers[q_id] = selected

            elif q_type == "single_select":
                default_idx = 0
                if default and default in options:
                    default_idx = options.index(default)
                selected = st.radio(
                    f"Select {q_id}",
                    options=options,
                    index=default_idx,
                    label_visibility="collapsed",
                )
                answers[q_id] = selected

            elif q_type == "text":
                text = st.text_area(
                    f"Enter {q_id}",
                    label_visibility="collapsed",
                    placeholder="Optional...",
                )
                answers[q_id] = text

            st.divider()

        submitted = st.form_submit_button("Search", type="primary")

        if submitted:
            specialties = answers.get("specialties", [])
            wilayas = answers.get("wilayas", [])

            if not specialties:
                st.error("Please select at least one specialty.")
                return
            if not wilayas:
                st.error("Please select at least one wilaya.")
                return

            st.session_state.answers = answers
            st.session_state.step = 3
            st.rerun()


def step3_search_progress():
    """Step 3: Execute search and show progress."""
    st.header("Step 3: Review and run")

    progress_bar = st.progress(0)
    status_text = st.empty()
    leads_text = st.empty()

    # Build search criteria
    context = BusinessContext(
        product=st.session_state.context.get("product", ""),
        target=st.session_state.context.get("target", ""),
        location="Algeria",
    )

    practice_type = st.session_state.answers.get("practice_type")
    if isinstance(practice_type, list):
        practice_type = ", ".join(practice_type) if practice_type else None

    criteria = SearchCriteria(
        context=context,
        specialties=st.session_state.answers.get("specialties", []),
        wilayas=st.session_state.answers.get("wilayas", []),
        practice_type=practice_type,
        raw_answers=st.session_state.answers,
    )

    # Execute search
    orchestrator = st.session_state.orchestrator

    identifier = st.session_state.get("search_id")
    saved = orchestrator.get_session(identifier) if identifier else None
    estimate = orchestrator.preflight(saved.criteria if saved else criteria,
                                    completed=saved.completed_queries if saved else ())
    st.write(f"{estimate['remaining_queries']} queries remaining · up to {estimate['maximum_requests']} provider requests")
    if estimate["estimated_cost_upper_usd"] is None:
        st.caption("Cost unknown. Set your current provider rates before a large search.")
    else:
        st.caption(f"Estimated upper cost: ${estimate['estimated_cost_upper_usd']} using your configured rates.")
    if identifier:
        st.code(identifier, language=None)
        st.caption("Save this search ID to resume after reopening the app.")
    if not st.button("Resume search" if identifier else "Start search", type="primary"):
        return

    async def run_search():
        session = saved or await orchestrator.create_search(criteria)
        st.session_state.search_id = session.search_id
        status_text.info(f"Search ID: {session.search_id}")
        async for update in orchestrator.execute_search(session):
            status = update.get("status")
            progress = update.get("progress", 0)
            current_wilaya = update.get("current_wilaya")
            leads_found = update.get("leads_found", 0)

            progress_bar.progress(progress / 100)
            if current_wilaya:
                status_text.info(f"Searching: {current_wilaya}")
            leads_text.info(f"Leads found: {leads_found}")

            if status == "completed":
                return session.leads
            elif status == "error":
                st.error(update.get("message", "Search failed"))
                return None
        return session.leads

    try:
        leads = asyncio.run(run_search())
        if leads is not None:
            st.session_state.leads = leads
            st.session_state.step = 4
            st.rerun()
    except Exception as e:
        st.error(f"Error during search: {e}")
        if st.button("Back"):
            st.session_state.step = 2
            st.rerun()


def step4_results():
    """Step 4: Display results."""
    st.header("Step 4: Results")

    leads = st.session_state.leads

    if not leads:
        st.warning("No leads found matching your criteria.")
        if st.button("Start Over"):
            reset_flow()
            st.rerun()
        return

    st.success(f"Found {len(leads)} qualified leads!")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Leads", len(leads))
    with col2:
        high_quality = sum(1 for lead in leads if lead.quality_level == "high")
        st.metric("High Quality", high_quality)
    with col3:
        with_phone = sum(1 for lead in leads if lead.phone)
        st.metric("With Phone", with_phone)
    with col4:
        with_website = sum(1 for lead in leads if lead.website)
        st.metric("With Website", with_website)

    st.divider()

    import pandas as pd

    df = pd.DataFrame(
        [
            {
                "Name": lead.name or "",
                "Specialty": lead.specialty or "",
                "Wilaya": lead.wilaya or "",
                "Phone": lead.phone or "",
                "Rating": lead.rating or "",
                "Reviews": lead.reviews_count or "",
                "Quality": lead.quality_level or "",
            }
            for lead in leads
        ]
    )

    st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()

    # Export to Excel
    col1, col2 = st.columns([1, 4])
    with col1:
        orchestrator = st.session_state.orchestrator
        excel_bytes = orchestrator.exporter.export(leads)
        st.download_button(
            label="Download Excel",
            data=excel_bytes,
            file_name="leads.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    with col2:
        if st.button("Start New Search"):
            reset_flow()
            st.rerun()


def main():
    """Main entry point."""
    if not check_password():
        return

    st.title("Lead Finder")
    st.caption("Find potential clients in Algeria")

    init_session_state()

    # Progress indicator
    steps = ["Input", "Questions", "Searching", "Results"]
    cols = st.columns(4)
    for i, (col, step_name) in enumerate(zip(cols, steps), 1):
        with col:
            if i < st.session_state.step:
                st.success(f"✓ {step_name}")
            elif i == st.session_state.step:
                st.info(f"→ {step_name}")
            else:
                st.text(f"○ {step_name}")

    st.divider()

    # Sidebar with logout
    with st.sidebar:
        st.header("Lead Finder v1.0")
        st.caption("Pharmaceutical sales tool for Algeria")
        identifier = st.text_input("Saved search ID")
        if st.button("Open saved search"):
            saved = st.session_state.orchestrator.get_session(identifier.strip())
            if saved is None:
                st.error("Search not found on this server.")
            else:
                st.session_state.search_id = saved.search_id
                st.session_state.context = saved.criteria.context.model_dump()
                st.session_state.answers = {**saved.criteria.raw_answers,
                                            "wilayas": saved.criteria.wilayas,
                                            "specialties": saved.criteria.specialties}
                st.session_state.leads = saved.leads
                st.session_state.step = 4 if saved.status.value == "completed" else 3
                st.rerun()
        st.divider()
        if st.button("Logout"):
            st.session_state.authenticated = False
            st.rerun()

    # Render current step
    if st.session_state.step == 1:
        step1_initial_input()
    elif st.session_state.step == 2:
        step2_clarifying_questions()
    elif st.session_state.step == 3:
        step3_search_progress()
    elif st.session_state.step == 4:
        step4_results()


if __name__ == "__main__":
    main()
