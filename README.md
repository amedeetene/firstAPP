---
title: Réconciliation DOF BEAC
emoji: 🏦
colorFrom: blue
colorTo: green
sdk: streamlit
sdk_version: 1.58.0
app_file: app.py
pinned: false
---

# Réconciliation des opérations financières — DOF/BEAC

Application de rapprochement entre un export SWIFT (source système) et le template de suivi interne DOF.

## Utilisation

1. Déposer `source_swift.csv` (séparateur `;`, décimale `,`)
2. Déposer `template_dof.csv` (séparateur `;`, décimale `,`)
3. Consulter les 4 indicateurs et le tableau de statut
4. Télécharger le rapport CSV pour Excel
