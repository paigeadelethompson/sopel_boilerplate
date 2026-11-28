"""Shared pytest fixtures for the bot test suite."""

import pytest

CONFIG = """
[core]
nick = bot
owner = tester
enable = coretasks
prefix = \\.

[bot]
greeting = hi
min_privilege_echo = none
"""


@pytest.fixture
def settings(configfactory):
    """A minimal config usable with botfactory.preloaded()."""
    return configfactory('bot.cfg', CONFIG)


@pytest.fixture
def op_settings(configfactory):
    """The same config, but .echo requires op privileges."""
    text = CONFIG.replace(
        'min_privilege_echo = none', 'min_privilege_echo = op')
    return configfactory('bot.cfg', text)


@pytest.fixture
def loaded(botfactory, settings):
    """A bot with this plugin set up."""
    return botfactory.preloaded(settings, ['bot'])


def sent_lines(bot):
    """Decode the raw lines the bot has sent."""
    return [
        raw.decode('utf-8', errors='replace').rstrip('\r\n')
        for raw in bot.backend.message_sent
    ]


def privmsgs(bot, target=None):
    """Extract PRIVMSG text, optionally filtered by target."""
    out = []
    for line in sent_lines(bot):
        if not line.startswith('PRIVMSG '):
            continue
        _, rest = line.split(' ', 1)
        dest, _, text = rest.partition(' :')
        if target and dest != target:
            continue
        out.append(text)
    return out
