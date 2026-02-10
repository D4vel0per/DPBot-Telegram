import asyncio
from enum import Enum
import json
import threading
from telegram import Bot, File, Update, Message
import telegram
from telegram.ext import ContextTypes, filters, MessageHandler, Application, CommandHandler
from google import genai
from google.genai import types
import os
from openai import OpenAI
import telegramify_markdown
import traceback
import requests

gemini = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
openai_client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"   
)

#DEFAULT COMMANDS

def get_prompt ():
    with open("prompt.txt", "r", encoding="utf-8") as file:
        return file.read()

async def start_command(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hola! Soy el bot de python que te puede ayudar a saber a cuánto está el BCV")

async def help_command(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        'Escribe "/bcv" para obtener las tasas actuales del BCV y "/mes" para obtener una lista de las tasas del mes.'
    )


#There are not custom commands for now, this is going to be a conversational bot.

#MESSAGE HANDLER

def system_instructions():
    with open("prompt.txt") as file:
        lines = file.readlines()

        filtered_lines = []
        current_line = ""

        for line in lines:
            if line.strip() != "":
                current_line += line.strip() + " "
            else:
                filtered_lines.append(current_line)
                current_line = ""

        filtered_lines.append(current_line)

        messages = [
            { 
                "role": "system",
                "content": line
            } for line in filtered_lines
        ]

        return messages


async def handle_unlimited_input(text: str):

    messages = system_instructions()

    messages.append({
        "role": "user",
        "content": text
    })

    completion = openai_client.chat.completions.create(
        model="deepseek/deepseek-r1-0528:free",
        messages=messages
    )

    return completion.choices[0].message.content

a = lambda: print("hola")

async def run_timer ():
    print("run timer, sleep for 5 seconds")
    await asyncio.sleep(5)
    print("slept enough, creating parts...")
    parts: list[types.Part | str] = await Waiter.get_parts()
    
    print("handling input...")
    response = await handle_input(parts)
    chat_id = Waiter.chat_id
    await TelegramAPI.send_text(chat_id=chat_id, text=response)
    Waiter.is_waiting = False
    
class WaiterTypes(Enum):
    Animation = "telegram.Animation"
    Audio = "telegram.Audio"
    Contact = "telegram.Contact"
    Dice = "telegram.Dice"
    Document = "telegram.Document"
    Game = "telegram.Game"
    Invoice = "telegram.Invoice"
    Location = "telegram.Location"
    PassportData = "telegram.PassportData"
    SequencePhotoSize = "Sequence[telegram.PhotoSize]"
    PaidMediaInfo = "telegram.PaidMediaInfo"
    Poll = "telegram.Poll"
    Sticker = "telegram.Sticker"
    Story = "telegram.Story"
    SuccessfulPayment = "telegram.SuccessfulPayment"
    Venue = "telegram.Venue"
    Video = "telegram.Video"
    VideoNote = "telegram.VideoNote"
    Voice = "telegram.Voice"
    Text = "str"
    
class Waiter:
    message_list: list[Message] = []
    type_list: list[WaiterTypes] = []
    is_waiting: bool = False
    chat_id: int

    @staticmethod
    def add_message(msg: Message, msg_type: WaiterTypes):
        enum_values = [ val.value for val in WaiterTypes ]
        if not msg_type.value in enum_values: return None

        print("adding message...")
        print(msg, msg_type)

        Waiter.type_list.append(msg_type)
        Waiter.message_list.append(msg)

    async def get_parts() -> list[types.Part | str]:
        parts: list[types.Part|str] = []

        for i in range(len(Waiter.type_list)):
            msg = Waiter.message_list[i]
            type_msg = Waiter.type_list[i]
            caption = msg.caption

            if type_msg is WaiterTypes.Document:
                file = await msg.effective_attachment.get_file()
                
                mime_type = msg.effective_attachment.mime_type
                content: bytes = TelegramAPI.get_file(file.file_path)

                part = types.Part.from_bytes(data=content, mime_type=mime_type)
                parts.append(part)
            elif type_msg is WaiterTypes.Text:
                parts.append(msg.text)

            if caption: parts.append(caption)

        return [ part for part in parts if part is not None ]

    
class TelegramAPI:
    api_url = os.getenv("TELEGRAM_API_URL")
    @staticmethod
    async def send_text(chat_id: int|str, text: str):
        api_url = TelegramAPI.api_url
        if not api_url: return

        method = "sendMessage"
        api_url += method

        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "MarkdownV2"
        }

        print("requesting...")
        print(json.dumps(payload))
        print(api_url)

        requests.post(
            url=api_url,
            json=payload
        )
    def get_file(file_path: str) -> bytes:
        response = requests.get(url=file_path)

        return response.content

    
def background_loop(loop: asyncio.AbstractEventLoop):
    asyncio.set_event_loop(loop)
    loop.run_forever()
    
def await_files(loop: asyncio.AbstractEventLoop):
    asyncio.run_coroutine_threadsafe(run_timer(), loop)

async def handle_files(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if Waiter.is_waiting == False:
        await_files(asyncio.get_event_loop())
        Waiter.is_waiting = True
        Waiter.chat_id = update.message.chat_id

    print("Todo bien hasta aquí -> 1")
    attachment = update.message.effective_attachment

    # SUPPORTED TYPES: DOCUMENT (JUST FOR NOW). SEQUENCE[PHOTOSIZE] IN NEXT UPDATE.

    if isinstance(attachment, telegram.Document):
        Waiter.add_message(msg=update.message, msg_type=WaiterTypes.Document)

    print("Todo bien hasta aquí -> 2")
    return

async def handle_input(contents: str|list[types.Part|str]):
    print("trying to get a response...")
    print(contents)
    try:
        response = gemini.models.generate_content(
            model="gemini-3-flash-preview", 
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=get_prompt()
            )
        )

        converted_response = telegramify_markdown.markdownify(
            response.text,
            max_line_length=None,
            normalize_whitespace=False
        )

        return converted_response
    except:
        traceback.print_exc()

async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    print("handle_message")
    if Waiter.is_waiting == False:
        await_files(loop=asyncio.get_event_loop())
        Waiter.is_waiting = True
        Waiter.chat_id = update.message.chat_id

    Waiter.add_message(msg=update.message, msg_type=WaiterTypes.Text)

#ERRORS

async def error(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    print(f"Update {update} caused the following error: {ctx.error}")

if __name__ == "__main__":
    print("Starting application...")

    app = Application.builder().connect_timeout(10) \
    .read_timeout(10) \
    .write_timeout(10) \
    .token(os.getenv("TELEGRAM_TOKEN")).build()

    commands = {
        'start': start_command,
        'help': help_command
    }

    for command in commands:
        app.add_handler(CommandHandler(command, commands[command]))
    
    app.add_handler(MessageHandler(filters.TEXT, handle_message))
    app.add_handler(MessageHandler(filters.ATTACHMENT, handle_files))
    app.add_error_handler(error)

    print("Handlers added succesfully, listening...")

    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=background_loop, args=(loop,), daemon=True)
    thread.start()

    app.run_polling()