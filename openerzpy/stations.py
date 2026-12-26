"""Waste types of the collection stations (Sammelstellen), see also lib/station_types.js.

`oil`, `glass`, `metal` and `textile` are known for every station (True/False). The other types may be empty,
which means unknown (the source was not checked for this type). `metal` is the umbrella term of
`cans` (aluminium, tinplate) and `scrap_metal`.
"""

STATION_TYPES = [
    'oil',
    'glass',
    'metal',
    'textile',
    'cans',
    'scrap_metal',
    'paper',
    'cardboard',
    'organic',
    'pet',
    'batteries',
    'plastic',
]

# materials (slug on recycling-map.ch) of the station types
RECYCLING_MAP_MATERIALS = {
    'oil': {'altoel'},
    'glass': {'glas'},
    'metal': {'aluminium', 'stahlblech', 'metalle'},
    'textile': {'textilien'},
    'cans': {'aluminium', 'stahlblech'},
    'scrap_metal': {'metalle'},
    'paper': {'papier'},
    'cardboard': {'karton'},
    'organic': {'gruengut', 'biogene'},
    'pet': {'pet'},
    'batteries': {'batterien'},
    'plastic': {'kunststoffe', 'kunststoff', 'pe'},
}
