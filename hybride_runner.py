import asyncio
import json
import os
from dotenv import load_dotenv
from playwright.async_api import async_playwright
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

# 1. Laad je geheime API-sleutel uit de .env file
load_dotenv()

async def run_draaiboek():
    # 2. Initialiseer ons "AI Brein" (we gebruiken gpt-4o-mini omdat die snel en goedkoop is)
    try:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    except Exception as e:
        print("❌ Fout bij laden LLM. Staat je OPENAI_API_KEY wel in het .env bestand?")
        return

    try:
        with open('draaiboek.json', 'r') as file:
            stappen = json.load(file)
    except FileNotFoundError:
        print("❌ Fout: Kan 'draaiboek.json' niet vinden.")
        return

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False) 
        context = await browser.new_context()
        page = await context.new_page()

        print("🚀 Start met het afspelen van het draaiboek...")

        for i, stap in enumerate(stappen):
            actie = stap.get("action")
            print(f"👉 Stap {i+1}: Uitvoeren van '{actie}'...")

            if actie == "goto":
                await page.goto(stap["url"])
            
            elif actie == "click":
                await page.locator(stap["selector"]).click()

            elif actie == "fill":
                await page.locator(stap["selector"]).fill(stap["value"])
            
            elif actie == "press":
                await page.keyboard.press(stap["key"])
            
            elif actie == "ai_task":
                print(f"   🧠 AI Taak gedetecteerd: '{stap['instruction']}'")
                print("   👀 De AI 'leest' nu de pagina...")
                
                # A: Haal alle leesbare tekst van de huidige pagina
                pagina_tekst = await page.inner_text("body")
                
                # We knippen de tekst even af om te voorkomen dat Wikipedia té lang is voor het model
                pagina_tekst = pagina_tekst[:8000] 

                # B: Bouw de prompt voor de LLM
                prompt = f"""Je bent een slimme web-assistent. Hier is de tekst van de webpagina waar je nu naar kijkt:
                
                {pagina_tekst}
                
                Taak van de gebruiker: {stap['instruction']}"""

                print("   🤔 De AI denkt na...")
                
                # C: Stuur de pagina + instructie naar het AI model
                response = llm.invoke([HumanMessage(content=prompt)])
                
                print("\n✨ --- AI ANTWOORD --- ✨")
                print(response.content)
                print("✨ ---------------------- ✨\n")
            
            else:
                print(f"⚠️ Onbekende actie: {actie}")

            await asyncio.sleep(1)

        print("✅ Draaiboek afgerond!")
        await asyncio.sleep(3) 
        await context.close()
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_draaiboek())