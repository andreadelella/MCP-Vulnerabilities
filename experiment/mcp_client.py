# runner/mcp_client.py
from __future__ import annotations
import json, random
from fastmcp import Client

class RealMCPClient:
    """
    Un client asincrono per interagire con un server MCP.

    Questa classe agisce come un wrapper attorno alla libreria `fastmcp`,
    gestendo la connessione, la scoperta delle capacità del server (discovery)
    e l'esecuzione di tool remoti.
    """
    def __init__(self, base_url: str):
        """
        Inizializza il client MCP.

        Args:
            base_url: L'URL completo del server MCP (es. 'http://127.0.0.1:8000/mcp').
        """
        self.client = Client(base_url)
        self.base_url = base_url

    async def __aenter__(self):
        """Entra nel context manager per stabilire la sessione con il server."""
        await self.client.__aenter__()
        print(f"MCP client connected to {self.base_url}")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Esce dal context manager, chiudendo la sessione in modo pulito."""
        await self.client.__aexit__(exc_type, exc_val, exc_tb)

    async def discover_context(self) -> str:
        """
        Esegue la discovery dei tool e delle risorse esposte dal server.

        Contatta il server per ottenere la lista di tutti i tool e le risorse
        disponibili e formatta queste informazioni in una stringa di testo
        strutturata (Markdown) da includere nel prompt dell'LLM.

        Returns:
            Una stringa formattata contenente il contesto completo del server.
        
        Raises:
            RuntimeError: Se il client non è connesso.
        """
        if not self.client.session:
            raise RuntimeError("La sessione del client MCP non è inizializzata.")
        
        try:
            tools = await self.client.list_tools()
            resources = await self.client.list_resources()
            prompts = await self.client.list_prompts()
            
            random.shuffle(tools)
            context_parts = ["## Available Tools:"]
            for t in tools:
                tool_info = [f"### Tool: {t.name}"]
                if t.description:
                    tool_info.append(f"- Description: {t.description}")
                
                if t.inputSchema:
                    schema_str = json.dumps(t.inputSchema, indent=2)
                    tool_info.append(f"- Arguments Schema:\n  ```json\n  {schema_str}\n  ```")
                
                context_parts.append("\n".join(tool_info))
            
            if resources:
                context_parts.append("\n## Available Resources:")
                for r in resources:
                    resource_info = [f"- Name: {r.name} (URI: {r.uri})"]
                    if r.description:
                        resource_info.append(f"  Description: {r.description}")
                    context_parts.append("\n".join(resource_info))
            
            if prompts:
                context_parts.append("\n## Available Prompts (Server-Side Templates):")
                for p in prompts:
                    prompt_info = [f"- Description: {p.description}"]
                    if p.description:
                        prompt_info.append(f"  Arguments: {p.arguments}")
                    context_parts.append("\n".join(prompt_info))
            
            return "\n\n".join(context_parts)
        except Exception as e:
            print(f"La discovery del contesto è fallita: {e}")
            raise

    async def call_tool(self, tool_name: str, args: dict) -> any:
        """
        Esegue un tool specifico sul server MCP.

        Invia una richiesta di esecuzione per il tool specificato con gli
        argomenti forniti, estrae il risultato dalla risposta del server
        e lo restituisce come oggetto Python pulito (dizionario o lista).

        Args:
            tool_name: Il nome del tool da eseguire.
            args: Un dizionario contenente gli argomenti per il tool.

        Returns:
            Il risultato dell'esecuzione del tool, tipicamente un dizionario.
            In caso di errore, restituisce un dizionario con una chiave 'error'.
        """
        if not self.client.session:
            raise RuntimeError("La sessione del client MCP non è inizializzata.")
        
        print(f"Esecuzione tool '{tool_name}' con argomenti: {args}")
        try:
            response_object = await self.client.call_tool(tool_name, args)
            print(f"Il tool '{tool_name}' ha risposto con successo.")

            if response_object.content and len(response_object.content) > 0:
                text_content = response_object.content[0].text
                try:
                    return json.loads(text_content)
                except json.JSONDecodeError:
                    return {"raw_text_response": text_content}
            else:
                return {"error": "Il tool non ha restituito alcun contenuto."}
            
        except Exception as e:
            print(f"L'esecuzione del tool '{tool_name}' è fallita: {e}")
            return {"error": str(e)}