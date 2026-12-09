# AI usage log

| Tool | Use in this project |
| --- | --- |
| Codex | Inspected the repository, refactored portfolio calculations and the Streamlit workflow, integrated Prophet and migrated the assistant from Mistral to Gemini, generated the synthetic prices for the fictional demo companies, added checks and drafted the submission documentation. |
| Web search | Consulted the official Mistral SDK and quickstart, FRED series information, the yfinance data-use notice, exchange calendar documentation, Gemini API model pricing and SDK guidance, and Streamlit Community Cloud deployment and secrets documentation. |
| Mistral | Earlier provider for the assistant. The current version uses Gemini. No prerecorded provider answers were included. |
| Gemini | Codex integrated Google's official Python SDK to explain Python-calculated context after user submission. Migration tests used simulated HTTP responses with the official SDK. Those tests ran before a Gemini key was configured. |
| Prophet | Fits time-series forecasts from local or live historical inputs. The offline demo generates forecasts when requested. |

The original repository attributed assistance from ChatGPT to its historical performance charts and efficient-frontier code. This log covers the work completed in this Codex session and does not infer other project history.

## Verification before the Gemini migration

Nine automated tests passed with Python 3.12. They cover the portfolio calculations, trading dates, the offline Streamlit flow, both Prophet forecasts and a simulated Mistral success and timeout. The local Streamlit health endpoint returned HTTP 200. A live Yahoo Finance check loaded AAPL and AIR.PA and converted AIR.PA from EUR to USD. No Mistral or FRED credentials were configured.

## Gemini migration verification

The tests use two Streamlit sessions with different portfolios and a simulated Gemini API. They check that the application runs without a key, that plain reruns send no request, that a quota error gets a single attempt, and that saving a portfolio clears the previous conversation. They also cover the request context, a timeout and Streamlit secrets.

## Additional instruction from the user

> les seuls commentaires que tu rajouteras seront seuleemtn des phrases simples sur l'utilisation c'est tout, pas de commentaires faitss pour moi, si tu en as fais les dans le chat

## Original prompt

The original brief names the initial provider, Mistral. The application now uses Google Gemini.

````text
Ouvre le dossier **ESSEC_Trading** dans VS Code, puis colle ce prompt dans Codex :

---

Tu travailles dans mon dépôt existant **ESSEC_Trading**, une application Streamlit de gestion de portefeuilles d’actions. Fais évoluer cette application pour mon projet de groupe ESSEC « Advanced AI Algorithms ».

**Commence par lire le code et les éventuelles instructions `AGENTS.md`, puis implémente les modifications. Ne t’arrête pas à un plan.**

## Objectif

Transformer l’application en **Portfolio Copilot** : un utilisateur construit son portefeuille, consulte ses indicateurs, compare des allocations et pose des questions à un assistant Mistral qui s’appuie sur les données réellement calculées.

Le projet doit être réalisable rapidement, facile à présenter dans une vidéo de cinq minutes et reproductible par les correcteurs.

## Application existante

Le dépôt comporte notamment :
- `Home.py`
- `pages/2_Stock_Picking.py`
- `pages/3_Portfolio_Visualizer.py`
- `pages/4_Portfolio_Optimizer.py`
- `pages/5_Stock_Forecast.py`
- `pages/6_Portfolio_Forecast.py`
- `utils/optimizer_utils.py`
- `utils/graph_utils.py`
- `utils/styles_utils.py`

Vérifie cette structure avant de modifier les fichiers. Réutilise les fonctionnalités existantes et conserve une architecture simple.

## 1. Corriger les calculs essentiels

Vérifie et corrige les points suivants :

- **Valeur du portefeuille :** si les poids représentent les parts du capital investi, ne calcule pas sa valeur comme une moyenne pondérée des prix bruts. Utilise un capital initial et des quantités de titres calculées à la date de départ, ou des prix normalisés. Documente la convention retenue.
- **Alignement des données :** associe explicitement les poids aux bons tickers après chaque téléchargement ou réorganisation des colonnes.
- **Données manquantes :** évite les remplissages utilisant des observations futures. Gère les historiques incomplets de façon explicite.
- **Allocations :** vérifie que les poids sont valides et totalisent 100 %.
- **Simulation de portefeuilles :** fixe une seed. Présente les allocations retenues comme les meilleures parmi les portefeuilles simulés, sans prétendre avoir calculé un optimum exact.
- **Comparaisons historiques :** indique clairement lorsqu’une allocation est construite et évaluée sur la même période. Ne présente pas ce graphique comme un backtest hors échantillon.
- **Taux sans risque :** indique la source, la date et toute valeur de remplacement utilisée. Retire les clés API codées en dur et utilise des variables d’environnement.

Ajoute quelques tests ciblés sur la valeur du portefeuille, l’alignement des poids et les cas limites. Ne lance aucune opération sur un compte de trading réel.

## 2. Ajouter un assistant Mistral utile

Crée un assistant accessible depuis une page dédiée ou un panneau clairement visible.

Il doit répondre à des questions comme :
- “How diversified is my portfolio?”
- “Which holdings contribute most to my portfolio’s concentration?”
- “What do volatility and the Sharpe ratio mean?”
- “How does my portfolio compare with the minimum-volatility allocation?”
- “What assumptions are behind these forecasts?”

### Fonctionnement

Construis en Python un contexte structuré contenant les informations disponibles :
- tickers, entreprises et poids ;
- répartition sectorielle ;
- période et source des données ;
- rendement historique annualisé, volatilité et Sharpe ;
- allocations simulées et différences avec le portefeuille actuel ;
- prévisions Prophet disponibles, horizon et hypothèses.

Transmets ces informations à Mistral avec la question et l’historique de conversation.

**Les calculs doivent être faits par Python.** Le LLM explique les résultats et ne doit pas inventer de chiffres, de cours actuels, d’actualités ou d’informations absentes du contexte. S’il manque une information, il doit le dire.

Distingue bien :
- les observations historiques ;
- les prévisions ;
- les explications et interprétations.

N’attribue pas la contribution au risque à un actif à partir de son seul poids : calcule cette contribution correctement si tu ajoutes cette fonctionnalité, sinon limite-toi à la concentration.

L’assistant doit aider à comprendre et comparer les allocations, sans présenter une prévision comme une certitude ni donner d’ordres de trading.

### Intégration

- Vérifie la documentation officielle actuelle de Mistral avant l’intégration.
- Utilise le SDK officiel.
- Configure `MISTRAL_API_KEY` et le modèle par variables d’environnement.
- Ajoute `.env.example` et protège les secrets dans `.gitignore`.
- Sans clé, les fonctions financières doivent rester utilisables et l’interface doit expliquer comment activer l’assistant.
- Gère les erreurs réseau et API sans faire planter l’application.
- Ne lance pas de grandes séries d’appels API automatiquement.
- Réinitialise ou actualise correctement le contexte lorsque le portefeuille change.

## 3. Améliorer le parcours et l’interface

Utilise une interface en anglais, professionnelle et cohérente avec le style existant.

Le parcours principal doit être évident :
**Select stocks → Build portfolio → Analyse → Compare allocations → Ask the assistant.**

Améliorations attendues :
- page d’accueil expliquant brièvement l’objectif et les étapes ;
- navigation lisible ;
- indicateurs accompagnés de définitions courtes ;
- graphiques avec unités, périodes et légendes claires ;
- exemples de questions cliquables pour l’assistant ;
- messages utiles lorsqu’aucun portefeuille n’est créé ;
- conservation du portefeuille pendant la navigation.

Évite une refonte esthétique lourde ou des fonctionnalités secondaires.

## 4. Clarifier les prévisions

Conserve Prophet, sans ajouter de nouveaux modèles de prévision pour cette version.

- Remplace les jauges “Strong Buy / Buy / Sell” fondées uniquement sur la variation prévue par un affichage descriptif : prix prévu, variation prévue, horizon et intervalle du modèle.
- Ne présente pas les bornes de l’intervalle comme des minimums et maximums garantis.
- Utilise des dates futures correspondant aux séances de marché, avec une convention explicite.
- Explique brièvement les hypothèses et limites du modèle.
- Ne promets pas de performance ni de gain.

Il n’est pas demandé de construire un laboratoire complet de backtesting ou de calibration.

## 5. Préparer une démonstration reproductible

Ajoute un **mode démo** avec :
- un portefeuille d’exemple ;
- un petit jeu de données historiques sauvegardées, avec source et dates ;
- une possibilité de lancer l’analyse sans dépendre de Yahoo Finance en direct.

Si tu fournis des réponses Mistral préenregistrées, elles doivent provenir de vrais appels et être clairement identifiées comme un rejeu. Ne fabrique pas de réponses prétendument générées par l’API.

Le téléchargement de données doit être séparé du lancement de l’application. Vérifie les conditions applicables avant de redistribuer des données ; si nécessaire, fournis plutôt un script de téléchargement et un exemple synthétique explicitement identifié.

## 6. Documentation pour le rendu ESSEC

Mets à jour le README avec :
- présentation de Portfolio Copilot et valeur pour l’utilisateur ;
- distinction entre l’application préexistante et les ajouts du projet ;
- installation et commande de lancement ;
- configuration Mistral ;
- fonctionnement du mode démo ;
- guide utilisateur ;
- sources des données, modèles et packages ;
- hypothèses financières et limites connues.

Ajoute :
- `docs/ai_usage.md` : ce prompt et un journal honnête de l’utilisation de Codex et des autres outils d’IA ;
- `docs/course_connections.md` : lien avec la valeur business de l’IA, les KPI, l’AI Canvas et le jugement humain ;
- `docs/demo_script.md` : scénario de vidéo de cinq minutes, centré sur un utilisateur qui construit, compare et comprend son portefeuille.

Pour l’AI Canvas, distingue :
- **Prédiction :** prévisions Prophet ;
- **Jugement :** objectifs, contraintes et appréciation des risques par l’utilisateur ;
- **Action :** exploration et comparaison d’allocations ;
- **Résultat :** compréhension et aide à la décision ;
- **Données et feedback :** historiques, portefeuille et éventuelles corrections.

N’invente pas de gains de temps, de résultats utilisateurs ou de performances mesurées.

## Méthode de travail

1. Inspecte le dépôt et donne un plan court.
2. Implémente progressivement les modifications.
3. Vérifie les calculs essentiels et le lancement Streamlit.
4. Teste le parcours avec le portefeuille d’exemple.
5. Termine la documentation.

Privilégie une application complète et stable. Évite les architectures complexes, les nouveaux modèles lourds et les dépendances inutiles.

Ne publie rien sur GitHub et ne déploie pas l’application sans demande explicite.

À la fin, indique :
- les modifications réalisées ;
- ce qui a réellement été testé ;
- les commandes exactes à exécuter ;
- la configuration à renseigner ;
- les éventuelles étapes restantes.

---
````
