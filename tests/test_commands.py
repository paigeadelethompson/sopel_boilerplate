"""Tests for the command callables, using Sopel's mock IRC backend."""

from sopel.tools.target import Channel

from conftest import privmsgs


def run(bot, triggerfactory, line, pattern=r'.*'):
    """Feed one line through the bot's dispatcher and return what it said."""
    bot.backend.clear_message_sent()
    trigger = triggerfactory(bot, line, pattern=pattern)
    bot.dispatch(trigger)
    for thread in bot.running_triggers:
        thread.join(timeout=5)
    return privmsgs(bot)


def join(bot, channel_name='#chan'):
    """Register a channel in the bot's memory so privileges can be checked."""
    channel = bot.make_identifier(channel_name)
    bot.channels[channel] = Channel(channel, bot.make_identifier)
    return channel


def test_bot_shows_help(loaded, triggerfactory):
    out = run(loaded, triggerfactory, ':tester!u@h PRIVMSG #chan :.bot')
    assert any('Commands:' in line for line in out)
    assert any('.echo' in line for line in out)
    assert any('bot v' in line for line in out)


def test_bare_bot_ignores_subcommands(loaded, triggerfactory):
    out = run(loaded, triggerfactory, ':tester!u@h PRIVMSG #chan :.bot echo hi')
    assert not any('Commands:' in line for line in out)


def test_ping_replies_pong(loaded, triggerfactory):
    out = run(loaded, triggerfactory, ':tester!u@h PRIVMSG #chan :.ping')
    assert any('pong' in line for line in out)


def test_echo_repeats_text(loaded, triggerfactory):
    out = run(loaded, triggerfactory, ':tester!u@h PRIVMSG #chan :.echo hello world')
    assert any(line == 'hello world' for line in out)


def test_echo_with_no_text_asks_for_some(loaded, triggerfactory):
    out = run(loaded, triggerfactory, ':tester!u@h PRIVMSG #chan :.echo')
    assert any('echo what?' in line for line in out)


def test_echo_refuses_in_privmsg(loaded, triggerfactory):
    out = run(loaded, triggerfactory, ':tester!u@h PRIVMSG bot :.echo hello')
    assert not any(line == 'hello' for line in out)
    assert any('private message' in line for line in out)


def test_echo_requires_configured_privilege(op_settings, botfactory,
                                            triggerfactory):
    bot = botfactory.preloaded(op_settings, ['bot'])
    join(bot)
    out = run(bot, triggerfactory, ':tester!u@h PRIVMSG #chan :.echo hello')
    assert not any(line == 'hello' for line in out)
    assert any('you need op' in line for line in out)


def test_hello_uses_configured_greeting(loaded, triggerfactory):
    out = run(loaded, triggerfactory, ':tester!u@h PRIVMSG #chan :.hello world')
    assert any(line == 'hi, world' for line in out)


def test_hello_defaults_to_caller(loaded, triggerfactory):
    out = run(loaded, triggerfactory, ':tester!u@h PRIVMSG #chan :.hello')
    assert any(line == 'hi, tester' for line in out)


def test_hello_counts_state(loaded, triggerfactory):
    run(loaded, triggerfactory, ':tester!u@h PRIVMSG #chan :.hello')
    assert loaded.memory['bot']['hello_count'] == 1


def test_config_is_admin_only(loaded, triggerfactory):
    out = run(loaded, triggerfactory, ':tester!u@h PRIVMSG #chan :.config')
    assert any('greeting = hi' in line for line in out)
    assert any('min_privilege_echo = none' in line for line in out)


def test_config_refuses_non_admin(op_settings, botfactory, triggerfactory):
    bot = botfactory.preloaded(op_settings, ['bot'])
    out = run(bot, triggerfactory, ':someoneelse!u@h PRIVMSG #chan :.config')
    assert any('only admins' in line for line in out)
