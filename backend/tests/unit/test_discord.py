from app.adapters.notify.channels import DiscordNotifier


async def test_discord_without_a_webhook_does_not_call_out() -> None:
    await DiscordNotifier("", timeout_sec=1).send("error", "database down")
