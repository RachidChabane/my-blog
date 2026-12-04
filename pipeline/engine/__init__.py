"""The direct engine: one Claude session per unit of judgment, everything else in Python.

A run is a slate of stages. Each stage is a ``StageProgram``: a Python function that
asks for a session only where a model has to decide something (search, write, judge,
revise) and does the rest itself (dedup, validation, gates, publish, commit).

Import-light: nothing here is imported by ``import pipeline``; the stage programs pull
``pipeline.stages.*`` and ``pipeline.gate.*`` lazily, inside functions.
"""
