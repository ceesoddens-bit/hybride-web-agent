import streamlit as st
import asyncio
import logging
import sys
from io import StringIO
from dotenv import load_dotenv
from browser_use.llm.openai.chat import ChatOpenAI
from browser_use import Agent, Browser, Controller, ActionResult
from browser_use.browser.session import BrowserSession
from browser_use.browser.events import NavigateToUrlEvent

# Initialiseer logging en omgeving
load_dotenv()

# Streamlit pagina configuratie
st.set_page_config(page_title="AI Web Agent", page_icon="🌐", layout="wide")

# Voeg custom styling toe
st.markdown("""
<style>
    .main {
        background-color: #f5f7f9;
    }
    .stTextArea textarea {
        font-size: 1.1rem;
    }
    .stButton button {
        width: 100%;
        background-color: #007bff;
        color: white;
    }
    .log-container {
        font-family: monospace;
        background-color: #1e1e1e;
        color: #d4d4d4;
        padding: 10px;
        border-radius: 5px;
        height: 300px;
        overflow-y: scroll;
    }
</style>
""", unsafe_allow_html=True)

# LLM setup (Using native browser_use ChatOpenAI instead of LangChain's)
def get_llm():
    return ChatOpenAI(model="gpt-4o-mini")

# --- Custom Controller (Voorgeprogrammeerde acties) ---
custom_controller = Controller()

@custom_controller.action('Voer bliksemsnel een Wikipedia zoekopdracht uit naar de opgegeven term via voorgeprogrammeerde JavaScript-acties zonder AI denktijd.')
async def snelle_wikipedia_zoekopdracht(term: str, browser_session: BrowserSession):
    # Stap 1: Navigeer direct via het event systeem
    await browser_session.event_bus.dispatch(NavigateToUrlEvent(url='https://wikipedia.org'))
    
    # Korte wachttijd voor het inladen
    await asyncio.sleep(2)
    
    # Stap 2: Voer JavaScript uit om het formulier direct in te vullen en te submitten
    cdp_session = await browser_session.get_or_create_cdp_session()
    js_code = f"""
    (function() {{
        let input = document.querySelector('input[name="search"]');
        if (input) {{
            input.value = '{term}';
            let form = input.closest('form');
            if (form) form.submit();
            return 'Success';
        }}
        return 'Input not found';
    }})()
    """
    await cdp_session.cdp_client.send.Runtime.evaluate(
        params={'expression': js_code, 'returnByValue': True, 'awaitPromise': True},
        session_id=cdp_session.session_id,
    )
    
    # Korte wachttijd om de resultatenpagina te laden voordat de AI overneemt
    await asyncio.sleep(2)
    return ActionResult(extracted_content=f"De term '{term}' is succesvol (voorgeprogrammeerd) ingevuld en gezocht op Wikipedia. Je kunt nu op deze geladen resultatenpagina direct de resultaten op het scherm lezen.")

# Hoofdscherm UI
st.title("🌐 AI Web Agent")
st.subheader("Laat een AI je browser besturen")

col1, col2 = st.columns([1, 1])

with col1:
    st.info("De agent kan navigeren, zoeken en data extraheren van elke website.")
    task_input = st.text_area(
        "Wat wil je dat de agent doet?",
        "Navigeer naar wikipedia.org, zoek naar 'Artificial Intelligence' en geef me de eerste alinea.",
        height=150
    )
    
    headless = st.toggle("Headless modus (browser verbergen)", value=True)
    use_fast_action = st.toggle("🚀 Gebruik VOORGEPROGRAMMEERDE zoekopdracht (overslaan trage AI denk-tijd voor eerste navigatie)", value=False)
    max_steps = st.slider("Maximaal aantal stappen", 1, 50, 20)
    
    start_btn = st.button("🚀 Start de Agent")

with col2:
    st.write("### Status & Logs")
    log_output = st.empty()
    status_msg = st.empty()

# Async loop handler voor Streamlit
async def run_agent_task(task, headless, max_steps, use_fast):
    browser = Browser(headless=headless)
    
    # Optioneel: Stuur de AI extreem geforceerd richting ons "domme" Python script voor de eerste actie
    final_task = task
    if use_fast:
        final_task = f"LET OP: Start JE ALLEREERSTE ACTIE met de custom tool 'snelle_wikipedia_zoekopdracht' om te zoeken naar het onderwerp uit deze taak: '{task}'. Probeer NIET zelf te navigeren. Lees DAARNA pas de inhoud van de pagina die is ingeladen."
        
    llm = get_llm()
    agent = Agent(
        task=final_task,
        llm=llm,
        browser=browser,
        controller=custom_controller
    )
    
    result = await agent.run(max_steps=max_steps)
    return result

if start_btn:
    if not task_input.strip():
        st.error("Voer eerst een taak in.")
    else:
        status_msg.info("De agent start op...")
        
        try:
            # Voer de agent uit in een nieuwe event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            with st.spinner("Agent voert stappen uit..."):
                result = loop.run_until_complete(run_agent_task(task_input, headless, max_steps, use_fast_action))
            
            status_msg.success("Taak voltooid!")
            
            st.divider()
            st.write("### 📝 Eindresultaat")
            
            # Extract content from result
            if result.history and result.history[-1].result:
                extracted = result.history[-1].result[-1].extracted_content
                if extracted:
                    st.success(extracted)
                else:
                    st.warning("De agent heeft de taak voltooid maar geen specifieke data geëxtraheerd.")
            else:
                st.error("Er is geen resultaat gevonden in de geschiedenis van de agent.")
            
            # Toon geschiedenis van stappen
            with st.expander("Bekijk uitgevoerde stappen"):
                for i, step in enumerate(result.history):
                    st.write(f"**Stap {i+1}**: {step.model_dump().get('result', ['Geen resultaat'])}")
        
        except Exception as e:
            status_msg.error(f"Fout opgetreden: {str(e)}")
            st.exception(e)
