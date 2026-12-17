# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (c) 2026 U3knOwn

"""Stand-in for Kodi's ``xbmc`` module, enough to import and drive the add-on.

Tests set ``INFO`` (InfoLabels), ``CONDITIONS`` and ``RPC`` (a function
answering JSON-RPC requests as dicts) and read ``LOG`` / ``BUILTINS``.
"""

import json
import time

import xbmcvfs

LOGDEBUG, LOGINFO, LOGWARNING, LOGERROR, LOGFATAL = 0, 1, 2, 3, 4
ISO_639_1, ISO_639_2, ENGLISH_NAME = 0, 1, 2

LOG: list[tuple[int, str]] = []
BUILTINS: list[str] = []
INFO: dict[str, str] = {}
CONDITIONS: dict[str, bool] = {}
RPC = None


def log(message, level=LOGDEBUG):
    LOG.append((level, message))


def getInfoLabel(label):
    return INFO.get(label, "")


def getCondVisibility(condition):
    """Look *condition* up in CONDITIONS.

    An expression not set as a whole combines its terms as Kodi does:
    ``|`` or, ``+`` and, ``!`` not, ``[...]`` groups.
    """
    return _evaluate(condition.strip())


def _split(expression, operator):
    """Split *expression* at the *operator*s outside brackets."""
    parts, depth, start = [], 0, 0
    for index, char in enumerate(expression):
        if char in "[(":
            depth += 1
        elif char in "])":
            depth -= 1
        elif char == operator and depth == 0:
            parts.append(expression[start:index].strip())
            start = index + 1
    parts.append(expression[start:].strip())
    return parts


def _evaluate(expression):
    if expression in CONDITIONS:
        return CONDITIONS[expression]
    alternatives = _split(expression, "|")
    if len(alternatives) > 1:
        return any(_evaluate(part) for part in alternatives)
    terms = _split(expression, "+")
    if len(terms) > 1:
        return all(_evaluate(part) for part in terms)
    if expression.startswith("!"):
        return not _evaluate(expression[1:].strip())
    if expression.startswith("[") and expression.endswith("]"):
        return _evaluate(expression[1:-1].strip())
    return False


def executebuiltin(command, wait=False):
    BUILTINS.append(command)


def executeJSONRPC(request):
    answer = RPC(json.loads(request)) if RPC else {}
    return json.dumps(answer)


def sleep(milliseconds):
    time.sleep(milliseconds / 1000)


def getLocalizedString(string_id):
    return f"#{string_id}"


def getLanguage(form=ENGLISH_NAME, region=False):
    return "English"


def getSkinDir():
    return "skin.estuary"


def translatePath(path):
    return xbmcvfs.translatePath(path)


class Monitor:
    def abortRequested(self):
        return False

    def waitForAbort(self, timeout=None):
        time.sleep(timeout or 0)
        return False


class Player:
    def isPlaying(self):
        return False

    def isPlayingVideo(self):
        # Kodi answers this and the condition Player.HasVideo from the same
        # player state, so a test sets either through CONDITIONS.
        return CONDITIONS.get("Player.HasVideo", False)

    def getPlayingFile(self):
        raise RuntimeError("nothing is playing")

    def getPlayingItem(self):
        raise RuntimeError("nothing is playing")

    def getTime(self):
        raise RuntimeError("nothing is playing")


class RenderCapture:
    """A Kodi that cannot capture the video: no ``composite``, no frames."""

    def getAspectRatio(self):
        return 0.0

    def capture(self, width, height):
        pass

    def getImage(self, msecs=0):
        return bytearray()


class Keyboard:
    def __init__(self, default="", heading="", hidden=False):
        self._text = default

    def doModal(self, autoclose=0):
        pass

    def isConfirmed(self):
        return False

    def getText(self):
        return self._text
