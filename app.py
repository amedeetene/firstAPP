# =============================================================================
# Application de réconciliation financière — DOF/BEAC
# =============================================================================

import streamlit as st
import pandas as pd
import io
import os

# =============================================================================
# ÉTAPE 1 — Configuration de la page
# =============================================================================
st.set_page_config(
    page_title="Réconciliation DOF",
    page_icon="🏦",
    layout="wide",
)

st.title("Réconciliation des opérations financières")
st.subheader("Direction des Opérations Financières — BEAC")
st.markdown("---")

# =============================================================================
# ÉTAPE 2 — Chargement des fichiers (upload ou valeurs par défaut)
# =============================================================================
DOSSIER_DATA = os.path.join(os.path.dirname(__file__), "data")

col_upload1, col_upload2 = st.columns(2)

with col_upload1:
    st.markdown("**Source SWIFT (export système)**")
    fichier_swift = st.file_uploader(
        "Déposer source_swift.csv",
        type="csv",
        key="swift",
    )

with col_upload2:
    st.markdown("**Template DOF (suivi interne)**")
    fichier_dof = st.file_uploader(
        "Déposer template_dof.csv",
        type="csv",
        key="dof",
    )


def lire_csv(source):
    if hasattr(source, "read"):
        return pd.read_csv(source, sep=";", decimal=",", dtype=str, encoding="utf-8-sig")
    return pd.read_csv(source, sep=";", decimal=",", dtype=str, encoding="utf-8-sig")


try:
    src_swift = lire_csv(
        fichier_swift if fichier_swift
        else os.path.join(DOSSIER_DATA, "source_swift.csv")
    )
    src_dof = lire_csv(
        fichier_dof if fichier_dof
        else os.path.join(DOSSIER_DATA, "template_dof.csv")
    )
except FileNotFoundError as e:
    st.error(f"Fichier introuvable : {e}. Veuillez déposer vos fichiers ci-dessus.")
    st.stop()

src_swift.columns = src_swift.columns.str.strip()
src_dof.columns   = src_dof.columns.str.strip()

def convertir_montant(serie):
    return (
        serie.str.replace(" ", "", regex=False)
             .str.replace(",", ".", regex=False)
             .astype(float)
    )

src_swift["montant"]       = convertir_montant(src_swift["montant"])
src_dof["montant_attendu"] = convertir_montant(src_dof["montant_attendu"])

# =============================================================================
# ÉTAPE 3 — Moteur de réconciliation
# =============================================================================
rapport = pd.merge(
    src_swift,
    src_dof,
    left_on="id_operation",
    right_on="ref_dof",
    how="outer",
    suffixes=("_swift", "_dof"),
).reset_index(drop=True)

def attribuer_statut(ligne):
    present_swift = pd.notna(ligne.get("id_operation"))
    present_dof   = pd.notna(ligne.get("ref_dof"))
    if present_swift and present_dof:
        ecart = abs(ligne["montant"] - ligne["montant_attendu"])
        return "Apparié OK" if ecart <= 0.01 else "Écart de montant"
    elif present_swift:
        return "Manquant côté DOF"
    else:
        return "Manquant côté Source"

rapport["statut"] = rapport.apply(attribuer_statut, axis=1)

EMOJI = {
    "Apparié OK":          "✅ Apparié OK",
    "Écart de montant":    "⚠️ Écart de montant",
    "Manquant côté DOF":   "❌ Manquant côté DOF",
    "Manquant côté Source":"❌ Manquant côté Source",
}
rapport["Statut"] = rapport["statut"].map(EMOJI)

total     = len(rapport)
apparies  = (rapport["statut"] == "Apparié OK").sum()
ecarts    = (rapport["statut"] == "Écart de montant").sum()
manquants = rapport["statut"].str.startswith("Manquant").sum()

# =============================================================================
# ÉTAPE 4 — Tableau de bord (indicateurs + tableau détaillé)
# =============================================================================
st.markdown("### Indicateurs de réconciliation")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Total opérations",  total)
m2.metric("Appariés OK",       int(apparies))
m3.metric("Écarts de montant", int(ecarts),
          delta=f"-{ecarts}" if ecarts else None, delta_color="inverse")
m4.metric("Manquants",         int(manquants),
          delta=f"-{manquants}" if manquants else None, delta_color="inverse")

st.markdown("---")
st.markdown("### Tableau détaillé")

colonnes_affichage = [
    "Statut",
    "id_operation", "ref_dof",
    "date_operation", "date_compta",
    "devise_swift", "devise_dof",
    "montant", "montant_attendu",
    "beneficiaire", "contrepartie",
]
colonnes_presentes = [c for c in colonnes_affichage if c in rapport.columns]

# Couleurs par statut — la colonne 'statut' reste dans rapport mais pas dans l'affichage
COULEURS_STATUT = {
    "Apparié OK":          "background-color: #d4edda",
    "Écart de montant":    "background-color: #fff3cd",
    "Manquant côté DOF":   "background-color: #f8d7da",
    "Manquant côté Source":"background-color: #f8d7da",
}
statuts_liste = rapport["statut"].tolist()

rapport_affiche = rapport[colonnes_presentes].copy()

def colorier_ligne(ligne):
    # Récupère le statut via l'index de la ligne (identique dans rapport et rapport_affiche)
    couleur = COULEURS_STATUT.get(statuts_liste[ligne.name], "")
    return [couleur] * len(ligne)

rapport_style = rapport_affiche.style.apply(colorier_ligne, axis=1)
st.dataframe(rapport_style, use_container_width=True, hide_index=True)

# =============================================================================
# ÉTAPE 5 — Export CSV compatible Excel français (UTF-8 BOM, séparateur ;)
# =============================================================================
st.markdown("---")

def formater_montant(valeur):
    if pd.isna(valeur):
        return ""
    # Format français : séparateur milliers = espace, décimale = virgule
    entier, dec = f"{valeur:,.2f}".split(".")
    entier_fr = entier.replace(",", " ")
    return f"{entier_fr},{dec}"

# Export : colonnes sans emoji + colonne Statut en texte brut
colonnes_export = [c for c in colonnes_presentes if c != "Statut"]
rapport_export  = rapport[colonnes_export].copy()
rapport_export.insert(0, "Statut", rapport["statut"])

for col in ["montant", "montant_attendu"]:
    if col in rapport_export.columns:
        rapport_export[col] = rapport_export[col].apply(formater_montant)

contenu_csv = rapport_export.to_csv(sep=";", index=False)
buffer = io.BytesIO()
buffer.write(contenu_csv.encode("utf-8-sig"))
buffer.seek(0)

st.download_button(
    label="Télécharger le rapport CSV",
    data=buffer,
    file_name="rapport_reconciliation_DOF.csv",
    mime="text/csv",
)
