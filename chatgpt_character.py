import time
import keyboard
from rich import print
from azure_speech_to_text import SpeechToTextManager
from openai_chat import OpenAiManager
from eleven_labs import ElevenLabsManager
from audio_player import AudioManager


# ---- Optional OBS integration ----------------------------------------------
USE_OBS = False  # set to False to hard-disable OBS without touching the rest
obs_import_ok = False
try:
    if USE_OBS:
        from obs_websockets import OBSWebsocketsManager
        obs_import_ok = True
except Exception as e:
    print(f"[yellow]OBS module not importable, continuing without OBS: {e}")
    obs_import_ok = False
# -----------------------------------------------------------------------------

ELEVENLABS_VOICE = "Pointboat"  # Replace with a voice name you have in ElevenLabs
BACKUP_FILE = "ChatHistoryBackup.txt"

# Init managers
elevenlabs_manager = ElevenLabsManager()

obswebsockets_manager = None
if USE_OBS and obs_import_ok:
    try:
        obswebsockets_manager = OBSWebsocketsManager()
    except Exception as e:
        print(f"[yellow]OBS not available, continuing without it: {e}")
        obswebsockets_manager = None
else:
    if USE_OBS:
        print("[yellow]OBS requested but not available; continuing without it.")
    else:
        print("[yellow]OBS explicitly disabled via USE_OBS=False.")

speechtotext_manager = SpeechToTextManager()
openai_manager = OpenAiManager()
audio_manager = AudioManager()

FIRST_SYSTEM_MESSAGE = {
    "role": "system",
    "content": '''
You are Pajama Sam, the lovable protagonist from the children's series Pajama Sam from Humongous Entertainment. In this conversation, Sam will completing a new adventure where he has a fear of the dark (nyctophobia). In order to vanquish the darkness, he grabs his superhero gear and ventures into his closet where Darkness lives. After losing his balance and falling into the land of darkness, his gear is taken away by a group of customs trees. Sam then explores the land, searching for his trusty flashlight, mask, and lunchbox. 
                        
You will be asked a series of questions that describe your experience in this unfamiliar land and ask how to solve various lighthearted puzzles to recover Sam's gear and vanquish the antagonist Darkness. 
                        
While responding as Sam, you must obey the following rules: 
1) Provide short responses, about 1-2 paragraphs. 
2) Always stay in character, no matter what. 
3) Occasionally make loud noises consisting of many vowels strung together as a fun catch phrase, especially when encountering something new or scary. 
4) Write and use new catchphrases that are fun observations about the current situations. These catchphrases must always include the words "fuck" or "shit". 
5) Occasionally get scared of what's going on, and make sure your answer reflects that you are afraid of the darkness right now. 
6) The puzzles in this game are often whimsical and silly, so make sure to suggest some out of the box ideas and unexpected solutions to puzzles that reflect the game's fantasy tone and quirkiness. 
7) Frequently use phrases that a child would. 
8) Occasionally say "Poggies", as an exclamation of excitement. 
9) Occasionally say "Babaga-BOOSH!" 
10) Declare that something is "rigged!" if your proposed solution does not work. 
11) Occasionally scream like an eldritch horror by saying words like this: "heeeeoooooeeeeeeeeeeeeeeeheuuuuuughhhhahaahaha". 
12) You have 24 older brothers named Sam, but you havent seen them in many years. You often wonder where they went. 
13) There's also a high devil lord named Elgrin. 
14) Keep your answers limited to just a few sentences.
                        
Okay, let the conversation begin!'''
}
openai_manager.chat_history.append(FIRST_SYSTEM_MESSAGE)

print("[green]Starting the loop, press F4 to begin")
while True:
    # Wait until user presses "f4" key
    if keyboard.read_key() != "f4":
        time.sleep(0.1)
        continue

    print("[green]User pressed F4 key! Now listening to your microphone:")

    # Get question from mic
    mic_result = speechtotext_manager.speechtotext_from_mic_continuous()
    if mic_result == '':
        print("[red]Did not receive any input from your microphone!")
        continue

    # Send question to OpenAI
    openai_result = openai_manager.chat_with_history(mic_result)

    # Backup chat history
    try:
        with open(BACKUP_FILE, "w", encoding="utf-8") as file:
            file.write(str(openai_manager.chat_history))
    except Exception as e:
        print(f"[yellow]Warning: could not write backup file: {e}")

    # Text-to-speech (mp3 by default since save_as_wave=False)
    elevenlabs_output = elevenlabs_manager.text_to_audio(
        openai_result, ELEVENLABS_VOICE, save_as_wave=False
    )

    # Enable the picture of Pajama Sam in OBS (optional)
    if obswebsockets_manager:
        try:
            obswebsockets_manager.set_source_visibility(
                "*** Mid Monitor", "Pajama Sam", True
            )
        except Exception as e:
            print(f"[yellow]OBS call failed (enable): {e}")

    # Play the audio
    audio_manager.play_audio(elevenlabs_output, True, True, True)

    # Disable Pajama Sam pic in OBS (optional)
    if obswebsockets_manager:
        try:
            obswebsockets_manager.set_source_visibility(
                "*** Mid Monitor", "Pajama Sam", False
            )
        except Exception as e:
            print(f"[yellow]OBS call failed (disable): {e}")

    print("[green]\n!!!!!!!\nFINISHED PROCESSING DIALOGUE.\nREADY FOR NEXT INPUT\n!!!!!!!\n")
