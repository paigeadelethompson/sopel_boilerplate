# bot

A minimal [Sopel](https://sopel.chat/) IRC bot boilerplate. It is a working bot
you can connect to a network as-is, and a clean starting point for your own
plugin: a few example commands, a typed config section, a CLI entry point that
finds its config automatically, and a pytest harness using Sopel's mock IRC
backend.

Everything lives in one editable INI file, `bot.cfg`. There is no config wizard:
edit the file, restart the bot.

## Layout

```
bot.cfg           # connection details ([core]) + plugin settings ([bot])
bot/
  __init__.py     # plugin: setup/shutdown, commands, reusable helpers
  config.py       # typed config section (BotSection)
  cli.py          # `bot` console command; defaults to ./bot.cfg
tests/
  conftest.py     # configfactory / botfactory fixtures and output helpers
  test_commands.py
  test_helpers.py
```

## Install

With Poetry:

```sh
poetry install
```

Or with plain pip:

```sh
pip install -e .
```

## Run

Edit `bot.cfg` before connecting: replace the `auth_username` and
`auth_password` placeholders (or change `auth_method`), and set `host`,
`channels`, `owner` and `admins` for your network.

```sh
poetry run bot
```

This starts Sopel with `./bot.cfg`. You can also run Sopel directly:

```sh
sopel -c bot.cfg
```

The installed console script passes anything else through to Sopel:

```sh
poetry run bot -c other.cfg    # use another config
poetry run bot stop            # stop the running instance
poetry run bot --version
```

Sopel reads `[core]` for connection details (nick, host, port, channels, owner,
flood protection) and `[bot]` for everything plugin-specific.

## Commands

Commands use the configured prefix (`prefix = \.` by default).

| Command | What it does |
| --- | --- |
| `.bot` | Command list and version |
| `.ping` | Reply with `pong` |
| `.echo <text>` | Say the rest of the line back (channel only; privilege configurable) |
| `.hello [name]` | Greet a nick (defaults to you), using `greeting` from `bot.cfg` |
| `.config` | Show non-secret plugin settings (admins only) |

Replies get Sopel's normal output prefix (the bot's nick). To send raw lines
without it, add `@plugin.output_prefix('')` to a command — see `_say()` in
`bot/__init__.py`.

## Configuration

`bot.cfg` is deliberately close to the example project's config: `[core]` keeps
all the same connection, `exclude`, prefix, flood and logging settings, and
`[bot]` mirrors the example plugin section so its keys can be renamed or
replaced with settings for your own plugin. Sopel ignores `[bot]` keys the
plugin does not define.

Only two `[bot]` keys are used by the example commands:

- `greeting` — the text `.hello` uses (default `hi`)
- `min_privilege_echo` — `none`, `voice`, `halfop` or `op` (default `none`)

In `[core]`:

- `nick`, `host`, `port`, `use_ssl`, `channels`, `owner`, `admins` — connection
  and identity
- `prefix`, `help_prefix` — command prefixes
- `flood_*` — Sopel's own rate limiting; tune here if your bot sends a lot
- `logging_channel` — optional channel for log lines; `setup()` joins it for
  you, so it only needs to be listed once
- `exclude` — optional list of bundled Sopel plugins to disable if you only
  want your own commands

## Extending the boilerplate

1. **Add a setting** — put a `types.ValidatedAttribute` (string/int),
   `types.ChoiceAttribute` (fixed choices) or `types.ListAttribute` (list) on
   `BotSection` in `bot/config.py`, then add it to `bot.cfg`.
2. **Add a command** — write a function in `bot/__init__.py` decorated with
   `@plugin.command(...)`, `@plugin.example(...)`, and `@_guarded`. The guards
   in that module cover channel-only checks (`_require_channel`), privilege
   checks (`_require_privilege`), argument parsing (`_arg`, `_split_page`) and
   paging (`_pages`).
3. **Add shared state** — anything commands, rules or threads need to share
   belongs in `bot.memory['bot']` (see `_state()`). Clean it up in `shutdown()`.
4. **React to every message** — uncomment the `plugin.rule` example at the
   bottom of `bot/__init__.py`.
5. **Add tests** — copy a case from `tests/test_commands.py`; `run()` feeds a
   raw IRC line through the dispatcher and returns what the bot said.

## Tests

```sh
poetry run pytest
```

The tests use Sopel's `configfactory` and `botfactory` fixtures, so no network
connection or real IRC server is needed.
