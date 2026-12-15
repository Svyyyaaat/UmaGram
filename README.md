# UmaGram

A Telegram bot for group chats: everyone raises their own horse girl and the bot races them once a day. The bot speaks Russian.

## How the game works

- `/horse` shows your horse girl, or offers to create one (name, then picture, by replying to the bot in the chat). The owner gets buttons to change the name and picture.
- `/horse @username`, or `/horse` in reply to someone, shows their horse girl.
- `/care` once a day: pick one of four activities, from safe to risky. All four average about +9 mood. Rest gives +9–10 and fails 5% of the time; a walk gives +10–12 (fails 10%); a snack gives +12–16 (fails 20%); training gives +16–22 but fails 30% of the time and then costs 10–18.
- Every day at 16:00 GMT+3 all horse girls in the chat race. The top three get 500, 300 and 100 fans. Mood 100 is five times as likely to win as mood 0.
- After a race the top half usually gains 10 mood and the bottom half usually loses 10; 20% of the time it is the other way round. Every horse girl also loses 5 mood a day.
- Every Monday at 12:00 GMT+3, horse girls not cared for in 7 days lose 10% of their fans (at least 100) and 20 mood.
- `/friendly_match` posts an open challenge with an Accept button. The first other player to tap it runs a one-on-one on the training field against the challenger, and the button stops working. No fans change; the winner usually gains 5 mood and the loser usually loses 5, reversed 20% of the time. There is no limit on friendly matches.
- `/top` shows the chat's fan ranking and mood ranking.

Horse girls are separate in every chat. All numbers are in `umagram/config.py`.

## Running

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
2. Install and start:

   ```sh
   pip install -r requirements.txt
   cp .env.example .env   # put the token in it
   python -m umagram
   ```

3. Add the bot to a group. It works with the default privacy mode: it only needs commands and replies to its own messages.

Data is stored in `umagram.db` (SQLite) next to where you start the bot; set `DB_PATH` to move it.

## Installing on an Ubuntu server

These steps keep the bot running in the background and start it again after a reboot. They need Ubuntu 22.04 or newer (Python 3.10+).

```sh
sudo apt update && sudo apt install -y git python3-venv
sudo useradd --system --home /opt/umagram --shell /usr/sbin/nologin umagram
sudo git clone https://github.com/Svyyyaaat/UmaGram.git /opt/umagram
cd /opt/umagram
sudo python3 -m venv .venv
sudo .venv/bin/pip install -r requirements.txt
sudo cp .env.example .env
sudo nano .env                      # put the BotFather token after BOT_TOKEN=
sudo chmod 600 .env
sudo chown -R umagram:umagram /opt/umagram
sudo cp deploy/umagram.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now umagram
```

Check that it is running, and watch its log:

```sh
systemctl status umagram
journalctl -u umagram -f
```

To update to a newer version:

```sh
cd /opt/umagram
sudo -u umagram git pull
sudo -u umagram .venv/bin/pip install -r requirements.txt
sudo systemctl restart umagram
```

The game's data is the single file `/opt/umagram/umagram.db`; copy it somewhere to back it up.

## Generated pictures (optional)

The bot can draw a picture for each care result and for the daily race, using the
OpenAI image API and the horses' own pictures as references. It is off unless both
of these are in `.env`:

```
OPENAI_API_KEY=sk-...
IMAGE_USERS=first_nick,second_nick
```

`IMAGE_USERS` is the list of Telegram usernames that get pictures (with or without
`@`, any letter case). Everyone else plays as before, with text only.

- **Care:** a listed player whose horse has a picture gets a drawing of what happened,
  which replaces the text result a few seconds later (one message: picture with the text under it) (816x816, low quality, about $0.035).
- **Daily race:** if at least one racer in the chat belongs to a listed player, the bot
  posts one picture of the race with the top finishers (up to 5 that have a picture)
  instead of the winner's photo (1536x1024, medium quality, about $0.08). The scene is
  picked at random from `RACE_SCENES` in `umagram/prompts.py`.

If a picture fails to generate, the bot carries on without it. Model, sizes and quality
are in `umagram/config.py`. Restart the bot after changing `.env`.

## Tests

```sh
pip install pytest pytest-asyncio
python -m pytest
```
