"""Wordify: vanity phone-number wordifications.

The public entry point is :class:`algorithm.wordifier.Wordifier`;
re-exported here (#177) so ``from algorithm import Wordifier`` works in
addition to the deep module import, which remains supported.
"""

from algorithm.wordifier import MAX_NUMBER_LENGTH, Wordifier, __version__

__all__ = ["MAX_NUMBER_LENGTH", "Wordifier", "__version__"]
