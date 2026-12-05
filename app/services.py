import httpx

async def ask_ai(api_key: str, model: str, prompt: str) -> str:
    if not api_key:
        return "AI не настроен. Добавь OPENAI_API_KEY в переменные окружения Render."
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"model": model, "messages": [{"role": "user", "content": prompt[:6000]}],
               "temperature": 0.7}
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post("https://api.openai.com/v1/chat/completions",
                                     headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"][:4000]

async def search_wikipedia(query: str) -> str:
    url = "https://ru.wikipedia.org/w/api.php"
    params = {"action": "opensearch", "search": query[:150], "limit": 5, "namespace": 0, "format": "json"}
    async with httpx.AsyncClient(timeout=15, headers={"User-Agent": "SherlokGram/1.0"}) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()
    if len(data) < 4 or not data[1]:
        return "Ничего не найдено."
    return "\n".join(f"• {title}\n{desc}\n{link}" for title, desc, link in zip(data[1], data[2], data[3]))
