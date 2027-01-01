CACHE_DIR = "/tmp/rob-cache"
os.makedirs(CACHE_DIR, exist_ok=True)

def snapshot_message_history(guild_id):
    history = list(guild_message_histories[guild_id])
    with open(f"{CACHE_DIR}/{guild_id}.json", "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False)

def populate_guild_message_history(guild_id):
    print(f"\n:: Populating message history for guild {guild_id}...")
    try:
        with open(f"{CACHE_DIR}/{guild_id}.json", "r", encoding="utf-8") as f:
            history = json.load(f)
        guild_message_histories[guild_id] = deque(history, maxlen=12)
        print(f":: Done")
    except FileNotFoundError:
        snapshot_message_history(guild_id)
        print(f":: No previous entries; created a snapshot now.")

async def send_random_message():
    while not client.is_closed():
        wait_time = random.randint(1, 10080) * 60
        print(f":: Waiting for {wait_time} seconds before sending a random message.")
        try:
            await asyncio.sleep(wait_time)
        except asyncio.CancelledError:
            raise

        for guild in list(client.guilds):
            try:
                config = load_config(guild.id)
                if not config["randomlyMessage"]:
                    continue
                channel = get_mail_channel(guild, config, force_general=True)
                if not channel:
                    continue
                response = await generate_response(f"Say something as {client.user.name} based on the chat history; focus on the last sent message. If there are no messages, start the conversation by saying something interesting. Your entire response must be seven words or less.", guild_message_histories[guild.id], config.get("model"), config, f"the {guild.name} server")
                await channel.send(response)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                print(f":: [WARN] Random message failed for guild {guild.id}: {e}")

_random_message_task = None
_broadcast_task = None

async def _broadcast_once():
    global changelog_checked
    try:
        await broadcast()
    except Exception as e:
        print(f":: [WARN] Changelog broadcast failed: {e}")
        changelog_checked = False

@client.event
async def on_ready():
    global changelog_checked, _random_message_task, _broadcast_task

    print(f':: Logged in as {client.user}')
    #print(":: Guilds:") # should not normally be enabled in large instances
    #for guild in client.guilds:
    #    print(f"- {guild.name} | owned by {guild.owner} | {guild.member_count} members")

    _ensure_cloud_worker()

    if _random_message_task is None or _random_message_task.done():
        _random_message_task = asyncio.create_task(send_random_message(), name="rob-random-message")

    if not change_status.is_running():
        change_status.start()

    if not changelog_checked:
        changelog_checked = True
        _broadcast_task = asyncio.create_task(_broadcast_once(), name="rob-changelog")
