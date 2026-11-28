"""Tests for the small, reusable helpers in bot/__init__.py."""

from bot import _arg, _guarded, _pages, _split_page


class FakeTrigger:
    """Just enough of a trigger for _arg()."""

    def __init__(self, arg):
        self.arg = arg

    def group(self, number):
        return self.arg if number == 2 else None


class FakeBot:
    """A bot that records what it says."""

    def __init__(self):
        self.said = []

    def say(self, message, *args, **kwargs):
        self.said.append(message)


def test_arg_returns_rest_of_line():
    assert _arg(FakeTrigger('  hello world  ')) == 'hello world'
    assert _arg(FakeTrigger(None)) == ''


def test_split_page_with_query_and_page():
    assert _split_page('kayos 3') == ('kayos', 3)


def test_split_page_with_bare_page():
    assert _split_page('3') == ('', 3)


def test_split_page_without_page():
    assert _split_page('hello world') == ('hello world', None)


def test_split_page_ignores_zero():
    assert _split_page('hello 0') == ('hello 0', None)


def test_pages_slices_one_page():
    items = list(range(10))
    assert _pages(items, 4, 2) == ([4, 5, 6, 7], 2, 3)


def test_pages_clamps_page_number():
    items = list(range(3))
    assert _pages(items, 2, 0) == ([0, 1], 1, 2)


def test_pages_reports_out_of_range():
    items = list(range(3))
    assert _pages(items, 2, 9) == ([], 9, 2)


def test_guarded_swallows_errors_and_replies():
    @_guarded
    def broken(bot, trigger):
        raise RuntimeError('boom')

    bot = FakeBot()
    broken(bot, FakeTrigger(''))
    assert len(bot.said) == 1
    assert 'command failed' in bot.said[0]


def test_guarded_passes_through_return_value():
    @_guarded
    def fine(bot, trigger):
        return 42

    assert fine(FakeBot(), FakeTrigger('')) == 42
