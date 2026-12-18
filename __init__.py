"""hermes-profile-isolation: on a Hermes that runs several profiles, an assistant neither reads nor sends a file of another one, nor gives another one orders.

Its one module registers what it needs through Hermes's documented hooks and middleware. Nothing here changes Hermes's code.
"""
import importlib

MODULES = ('others',)


def register(ctx):
    for name in MODULES:
        importlib.import_module(f'.{name}', __name__).register(ctx)
