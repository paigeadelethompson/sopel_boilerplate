"""Config section and helpers for the ``bot`` plugin.

The plugin defines its own ``[bot]`` section on top of Sopel's ``[core]``
section, so connection details, owners, channels and plugin settings all live
in one editable file (``bot.cfg`` by default). No config wizard: edit the file,
restart the bot.
"""

from __future__ import annotations

from sopel.config import types


class BotSection(types.StaticSection):
    """Settings for the bot plugin, read from the ``[bot]`` INI section."""

    # Text used by the .hello command. ValidatedAttribute also converts the
    # raw INI string to the given type when you pass one (e.g. `int`).
    greeting = types.ValidatedAttribute(
        'greeting',
        default='hi',
    )

    # Minimum channel privilege needed for .echo. One of `none`, `voice`,
    # `halfop` or `op`; see PRIVILEGES in bot/__init__.py.
    min_privilege_echo = types.ChoiceAttribute(
        'min_privilege_echo',
        choices=['none', 'voice', 'halfop', 'op'],
        default='none',
    )
