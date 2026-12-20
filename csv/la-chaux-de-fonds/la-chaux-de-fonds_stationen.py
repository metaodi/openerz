#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collection points (Déchèterie, Ecopoints) of La Chaux-de-Fonds.

The points come from the map of MEMODéchets, like for all municipalities of MEMODéchets: see
csv/memodechets/memodechets_stationen.py (this script only runs it for La Chaux-de-Fonds).

Not run by generate_csvs.sh: run it manually to update csv/la-chaux-de-fonds/la-chaux-de-fonds_stationen.csv.

Usage:
  uv run csv/la-chaux-de-fonds/la-chaux-de-fonds_stationen.py
"""
import importlib.util
import os

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'memodechets', 'memodechets_stationen.py')
spec = importlib.util.spec_from_file_location('memodechets_stationen', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.main(['la-chaux-de-fonds'])
