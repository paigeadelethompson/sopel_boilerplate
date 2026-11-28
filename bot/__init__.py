"""A minimal Sopel bot: starter commands and reusable helpers.

Commands::

    .bot                 list commands and version
    .ping                check that the bot is alive
    .echo <text>         say <text> back (privilege configurable)
    .hello [name]        greet someone, using ``greeting`` from bot.cfg
    .config              show non-secret plugin settings (admins only)

This module is the boilerplate's main extension point: add new commands here,
put their settings in :mod:`bot.config`, and wrap their bodies in
:func:`_guarded` so a failure in one command cannot take down the dispatcher.
"""

from __future__ import annotations

import functools
import logging
import time

from sopel import plugin

from .config import BotSection

LOGGER = logging.getLogger('sopel.bot')

__version__ = '0.1.0'

#: Privilege names understood by ``min_privilege_echo`` (and any other
#: ``min_privilege_*`` setting you add to BotSection).
PRIVILEGES = {
    'none': 0,
    'voice': plugin.VOICE,
    'halfop': plugin.HALFOP,
    'op': plugin.OP,
}


def setup(bot):
    """Set up the plugin: config section, logging channel, shared state."""
    bot.settings.define_section('bot', BotSection)

    # Sopel's channel logger only writes to `logging_channel`; it never joins
    # it. Add it to the join list here so logging works without duplicating
    # the channel in two config options.
    channel = bot.settings.core.logging_channel
    if channel:
        channels = [str(c) for c in bot.settings.core.channels]
        if str(channel) not in channels:
            bot.settings.core.channels = channels + [str(channel)]

    # bot.memory survives for the life of the process. Anything shared between
    # commands, rules and background threads belongs here.
    state = bot.memory.setdefault('bot', {})
    state['started'] = time.time()
    state['hello_count'] = 0

    LOGGER.info('bot plugin ready (greeting=%r)', bot.settings.bot.greeting)


def shutdown(bot):
    """Tidy up on shutdown.

    If you start background threads or open files, stop/close them here.
    """
    state = bot.memory.get('bot')
    if not state:
        return
    LOGGER.info(
        'bot plugin shutting down after %d greeting(s)',
        state.get('hello_count', 0),
    )
    state.clear()


# ---------------------------------------------------------------- helpers
def _state(bot):
    """The plugin's shared state dictionary."""
    return bot.memory.setdefault('bot', {})


def _settings(bot):
    """The ``[bot]`` config section."""
    return bot.settings.bot


def _say(bot, message):
    """Send a normal reply through the current destination.

    Sopel adds its configured output prefix (usually the bot's nick) to these
    replies. For raw lines with no prefix, decorate the command with
    ``@plugin.output_prefix('')`` and use ``bot.say(message, target)``.
    """
    bot.say(message)


def _guarded(func):
    """Keep a command failure out of Sopel's ugly error line.

    A broken command should never take the dispatcher down with it: log the
    traceback and answer with something the caller can act on.
    """
    @functools.wraps(func)
    def wrapper(bot, trigger):
        try:
            return func(bot, trigger)
        except Exception:
            LOGGER.exception('command failed: %s', func.__name__)
            _say(bot, 'command failed — try again or ask an operator')
    return wrapper


def _require_channel(bot, trigger):
    """Return an error string if this trigger came from a private message.

    Done as an explicit check rather than via ``@plugin.require_chanmsg``:
    the ordering of decorator attribute copies can stop a command from being
    registered when two plugin decorators are stacked.
    """
    if trigger.is_privmsg:
        return 'that works in a channel, not in private message'
    return None


def _require_privilege(bot, trigger, level_name):
    """Return an error string if the sender lacks the required privilege.

    The returned text has no prefix: callers pass it to :func:`_say`.
    """
    level = PRIVILEGES.get((level_name or 'none').lower(), 0)
    if not level:
        return None
    if trigger.is_privmsg:
        return None
    channel = bot.channels.get(trigger.sender)
    if channel is None:
        return None
    if channel.has_privilege(trigger.nick, level):
        return None
    return f'you need {level_name} to do that'


def _arg(trigger):
    """The rest of the command line, or ``''`` when there were no parameters.

    ``Command.PATTERN_TEMPLATE`` makes group 2 ``None`` when the command was
    given with no arguments, so it can never be dereferenced directly.
    """
    return (trigger.group(2) or '').strip()


def _split_page(text):
    """Split a query from a trailing page number.

    ``.list foo 3`` -> ``('foo', 3)``; ``.list 3`` -> ``('', 3)``.

    :return: a ``(query, page)`` tuple; page is ``None`` if not given
    """
    text = (text or '').strip()
    # a bare number is "page N", not a query for the string "N"
    if text.isdigit():
        page = int(text)
        if page > 0:
            return '', page
    parts = text.rsplit(' ', 1)
    if len(parts) == 2 and parts[1].isdigit():
        page = int(parts[1])
        if page > 0:
            return parts[0].strip(), page
    return text, None


def _pages(items, per_page, page):
    """Slice one page out of ``items``.

    :return: a ``(slice, page_number, page_count)`` tuple. An out-of-range
        page is returned unclamped (with an empty slice) so the caller can
        report it rather than silently showing a different page.
    """
    per_page = max(1, int(per_page or 1))
    count = max(1, -(-len(items) // per_page))
    page = max(1, int(page or 1))
    if page > count:
        return [], page, count
    start = (page - 1) * per_page
    return items[start:start + per_page], page, count


# --------------------------------------------------------------- commands
@plugin.command('bot', 'bot help')
@plugin.example('.bot')
@_guarded
def cmd_help(bot, trigger):
    """Show the list of bot commands."""
    # `.bot help` also matches this rule (the bare-command regex allows
    # trailing parameters), so bail out and let a specific subcommand answer.
    if _arg(trigger):
        return
    _say(bot, 'Commands: .bot | .ping | .echo <text> | .hello [name] | .config')
    _say(bot, f'bot v{__version__}')


@plugin.command('ping')
@plugin.example('.ping')
@_guarded
def cmd_ping(bot, trigger):
    """Check that the bot is alive."""
    _say(bot, 'pong')


@plugin.command('echo', 'bot echo')
@plugin.example('.echo hello world')
@_guarded
def cmd_echo(bot, trigger):
    """Say the rest of the line back, if the caller has privilege."""
    error = _require_channel(bot, trigger)
    if error:
        _say(bot, error)
        return

    error = _require_privilege(
        bot, trigger, _settings(bot).min_privilege_echo)
    if error:
        _say(bot, error)
        return

    text = _arg(trigger)
    if not text:
        _say(bot, 'echo what? try: .echo hello')
        return
    _say(bot, text)


@plugin.command('hello', 'bot hello')
@plugin.example('.hello')
@plugin.example('.hello world')
@_guarded
def cmd_hello(bot, trigger):
    """Greet a nick (defaults to the caller), using ``greeting`` from bot.cfg."""
    name = _arg(trigger) or trigger.nick
    state = _state(bot)
    state['hello_count'] = state.get('hello_count', 0) + 1
    _say(bot, f'{_settings(bot).greeting}, {name}')


@plugin.command('config', 'bot config')
@plugin.example('.config')
@_guarded
def cmd_config(bot, trigger):
    """Show non-secret plugin settings (admins only)."""
    if not (trigger.admin or trigger.owner):
        _say(bot, 'only admins can view bot settings')
        return
    settings = _settings(bot)
    _say(bot, f'greeting = {settings.greeting}')
    _say(bot, f'min_privilege_echo = {settings.min_privilege_echo}')


# -------------------------------------------------------- incoming messages
# Uncomment this block to run code for every channel message. Keep it quick:
# Sopel runs low-priority, non-threaded rules on the main loop.
#
# @plugin.rule('.*')
# @plugin.priority('low')
# @plugin.thread(False)
# def watch_channel(bot, trigger):
#     """Called for every line that is not already handled as a command."""
#     pass
