"""Row 14 of MUTANTS.txt: rebase drops."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/savefile/manifest.py',
     'IdKind.FEATURE: frozenset(features(rules)),',
     'IdKind.FEATURE: frozenset(features(rules)) - {f for fs in cast_features(rules).values() for f in fs},'),
    ('ashfall_app/engine/savefile/manifest.py',
     'from ..validate.unlock_known import features\n',
     'from ..validate.unlock_known import features\nfrom ..people.castparts import cast_features\n'),
]
