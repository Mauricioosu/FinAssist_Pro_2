import json
import logging
import os
import sys

import aiofiles
import chainlit as cl
import plotly.graph_objects as go

logger = logging.getLogger(__name__)

current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.abspath(os.path.join(current_dir, ".."))
sys.path.append(root_dir)

from src.ai.controller import AIController
from src.core.database import get_session, init_db

DATA_DIR = os.path.join(root_dir, "data")
PROFILE_PATH = os.path.join(DATA_DIR, "perfil_investidor.json")


async def load_profile_name() -> str | None:
    """Load the user's profile name asynchronously."""

    if not os.path.exists(PROFILE_PATH):
        return None

    try:
        async with aiofiles.open(
            PROFILE_PATH,
            "r",
            encoding="utf-8",
        ) as file:
            content = await file.read()

        data = json.loads(content)

        if not isinstance(data, dict):
            return "Investidor"

        name = data.get("nome")

        if isinstance(name, str) and name.strip():
            return name

        return "Investidor"

    except (OSError, ValueError):
        logger.warning("Could not load the user profile.")
        return "Investidor"


async def save_profile_name(nome):
    """
    Salva o nome para as próximas sessões de forma assíncrona.
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    data = {"nome": nome, "perfil": "Moderado"}
    async with aiofiles.open(PROFILE_PATH, "w", encoding="utf-8") as f:
        await f.write(json.dumps(data, ensure_ascii=False, indent=4))


@cl.on_chat_start
async def start():
    await init_db()
    await cl.Message(content="👋 **FinAssist Pro 2** iniciando...").send()

    nome_usuario = await load_profile_name()

    async with get_session() as session:
        controller = AIController(session)
        await controller.warm_up()

    if not nome_usuario:
        await cl.Message(
            content="👋 Olá! Bem-vindo ao **FinAssist Pro 2**.\nSou seu mentor financeiro pessoal e 100% offline."
        ).send()
        res = await cl.AskUserMessage(
            content="Como você gostaria de ser chamado?", timeout=60
        ).send()
        if res:
            nome_usuario = res.get("output", "Investidor")
            await save_profile_name(nome_usuario)
            await cl.Message(
                content=f"Prazer, **{nome_usuario}**! Configurando seu banco de dados seguro..."
            ).send()
    else:
        await cl.Message(content=f"👋 Bem-vindo de volta, **{nome_usuario}**!").send()

    await cl.Message(
        content="O sistema está pronto para uso! 🚀\n\n*Pode falar: 'Gastei 50 no Uber' ou 'Relatório de Janeiro'*"
    ).send()


@cl.on_message
async def main(message: cl.Message) -> None:
    """Process messages and render structured AI responses."""

    async with get_session() as session:
        controller = AIController(session)

        msg = cl.Message(content="")
        await msg.send()

        response = await controller.process_query(message.content)

        msg.content = response.text

        if response.chart is not None:
            chart = response.chart

            figure = go.Figure(
                data=[
                    go.Pie(
                        labels=chart.labels,
                        values=[float(value) for value in chart.values],
                        hole=0.4,
                    )
                ]
            )

            figure.update_layout(title_text=chart.title)

            msg.elements = [
                cl.Plotly(
                    name="expenses",
                    figure=figure,
                    display="inline",
                )
            ]

        await msg.update()
