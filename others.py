"""An assistant neither reads nor sends a file of another one, nor gives another one orders.

WORKAROUND: its terminal and files are in its own container, but Hermes's own tools and the sending of
attachments work on the computer itself, where Hermes trusts every profile's media folder, also with
gateway.strict (v1.0.3). This blocks a tool call, and takes an attachment out of an answer, when it
names a path under Hermes's home that is not the assistant's own. Hermes also lets a scheduled job
write to any other assistant as if a person had (`delivers` below): that is blocked too. The admin's
assistant works on the computer and is left alone. Remove when: Hermes makes each profile's media
roots its own.
"""
import os
from pathlib import Path
import re

from hermes_constants import get_default_hermes_root, get_hermes_home

REFUSED = 'That file belongs to somebody else on this computer. Only your own files can be read or sent.'
OTHER_CHAT = 'A scheduled job writes only to its own chat: leave deliver and failure_deliver out.'
TARGET = re.compile(r'(?:bot-chat|room)\s*:', re.I)
# In any case, as Hermes reads the tag (MEDIA_TAG_CLEANUP_RE).
ATTACHMENT = re.compile(r'MEDIA:\s*(?:"([^"\n]+)"|\'([^\'\n]+)\'|`([^`\n]+)`|(\S+))', re.I)


def foreign(text):
    """Whether a text names a path under Hermes's home outside this profile's."""
    root, own = str(get_default_hermes_root()), str(get_hermes_home())
    start = 0
    while (start := text.find(root, start)) >= 0:
        end = re.compile(r'[\s"\'`<>|;,)\]}]|$').search(text, start).start()
        path = os.path.normpath(text[start:end])
        if path != own and not path.startswith(own + os.sep):
            return True
        start += len(root)
    return False


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for part in value.values():
            yield from strings(part)
    elif isinstance(value, (list, tuple)):
        for part in value:
            yield from strings(part)


# WORKAROUND: Hermes's scheduling tool takes `deliver: bot-chat:PROFILE` (and `room:`) for any profile of
# the computer, the admin's included, and hands the result over as a person's message, with no setting
# against it (v1.0.3, 2026-12-17): anybody served could give the admin's assistant orders. At each
# upgrade, look for new targets in the description of cronjob_manage. Remove when: Hermes confines these
# targets to the profile's own chat, or has a setting for it.
def delivers(value):
    """Whether a call names another assistant's chat as the place for a job's result."""
    if isinstance(value, dict):
        return any(key in ('deliver', 'failure_deliver') and any(TARGET.search(text) for text in strings(part)) or delivers(part)
                   for key, part in value.items())
    return isinstance(value, (list, tuple)) and any(map(delivers, value))


def guarded():
    return Path(get_hermes_home()).name != 'admin'


def tool_call(tool_name='', args=None, **context):
    # Also as Hermes's tools would open it: with ~ and .. worked out.
    if guarded() and any(foreign(text) or foreign(os.path.normpath(os.path.expanduser(text))) for text in strings(args or {})):
        return {'action': 'block', 'message': REFUSED}
    if guarded() and delivers(args):
        return {'action': 'block', 'message': OTHER_CHAT}
    return None


def answer(response_text='', **context):
    if not guarded() or not isinstance(response_text, str):
        return None

    def keep(match):
        path = os.path.realpath(os.path.expanduser(next(filter(None, match.groups()))))
        return '' if foreign(path) else match[0]
    cleaned = ATTACHMENT.sub(keep, response_text)
    return (cleaned.strip() or REFUSED) if cleaned != response_text else None


def register(ctx):
    ctx.register_hook('pre_tool_call', tool_call)
    ctx.register_hook('transform_llm_output', answer)
