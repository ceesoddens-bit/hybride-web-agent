import asyncio
import logging
from dotenv import load_dotenv
from browser_use import Agent
from browser_use.llm.openai.chat import ChatOpenAI

# Configureer logging zodat we in de terminal kunnen zien welke stappen en beslissingen 
# de agent (en de LLM) maakt tijdens het uitvoeren en navigeren.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# Laad de omgevingsvariabelen (inclusief API-sleutels) vanuit het .env bestand
load_dotenv()

async def main():
    # 1. Initialiseer de LLM
    # De API-sleutel (OPENAI_API_KEY) wordt automatisch uit de environment variables gehaald.
    logging.info("Initialiseren van het LLM-model...")
    llm = ChatOpenAI(model="gpt-4o-mini")

    # 2. Definieer de taak in natuurlijke taal
    # Dit is de taak die de agent zelfstandig moet gaan uitvoeren in de browser.
    task_description = (
        'Navigeer naar wikipedia.org, zoek naar het artikel over "Kunstmatige intelligentie", '
        'en print de eerste alinea in de terminal.'
    )
    logging.info(f"Taak voor de agent: '{task_description}'")

    # 3. Maak de Agent aan van de browser-use library
    # De Agent plant de acties die hij op de DOM moet uitvoeren. In plaats van de volledige, zware HTML 
    # naar de LLM te sturen (wat te veel context window zou kosten), filtert browser-use de DOM
    # en haalt hier alleen de interactieve (bijv. knoppen, links, input-velden) en direct zichtbare 
    # elementen uit. Dit maakt het plannen veel effectiever en sneller.
    agent = Agent(
        task=task_description,
        llm=llm,
    )

    # 4. Voer de agent uit
    # agent.run() start automatisch een achterliggende browser (via Playwright).
    # De agent bekijkt de pagina, en bepaalt dan de volgende stap (bijv. typ in veld X, klik op knop Y)
    # tot het doel behaald is. De resultaten van deze acties en de redenaties worden opgeslagen en afgerond.
    logging.info("Starten van de agent (dit opent een browser en voert de stappen uit)...")
    result = await agent.run()

    # 5. Handel het uiteindelijke resultaat af
    logging.info("Taak succesvol voltooid. Hieronder volgt het eindresultaat:")
    print("\n" + "="*40)
    print("RESULTAAT:")
    print("="*40)
    # Het resultaat van browser-use is een object, we pakken de laatste output uit de geschiedenis
    if result.history and result.history[-1].result:
        print(result.history[-1].result[-1].extracted_content)
    else:
        print(result)
    print("="*40 + "\n")

if __name__ == "__main__":
    # Start de asynchrone event loop voor dit script
    asyncio.run(main())
