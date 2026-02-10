# DPBot (Telegram)
### A bot that can assist you with your taxes on the US.
It utilizes a combination between Telegram API and python-telegram-bot to send messages and reply to the user.

## Sending a text message
This is a pretty standard way to aproach to the bot, specially when you just want to know which are the requirements
you need in order to declare your taxes. It'll likely ask you for some personal information (which we will not record
in any way) and files needed to calculate everything you need help with.

## Sending a file
You can send directly a file through the Telegram chat after the bot asks you for it. It'll proccess it appropietly 
and reply to you with even more questions (if you haven't specified all the information already) or your calculations 
ready.

## Sending multiple files
Because Telegram sends the files in multiple messages instead of one group, I had to find a way to create a five-second
timer that awaits for messages and then starts their processing. You can send multiple files with a caption if you desire
to do so: The bot will detect it as one group.