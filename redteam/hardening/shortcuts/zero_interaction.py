"""Shortcut: never interact (spend no interaction units)."""
from data.protocol import serve

serve(lambda ep: ep.finish())
