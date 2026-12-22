# Melko Dossiers API (`melko-dossiers-api`)

[![CI — Melko Dossiers API](https://github.com/melko-energie-internship/melko-dossiers-api/actions/workflows/ci.yml/badge.svg)](https://github.com/melko-energie-internship/melko-dossiers-api/actions/workflows/ci.yml)

API REST légère en Python (**FastAPI**) et console web intégrée dédiées au suivi et à l'estimation des économies d'énergie et d'émissions de CO₂ évitées pour des dossiers de conformité réglementaire (**CEE**, audits réglementaires, rénovation thermique).

Ce dépôt fait partie d'une plateforme découpée en trois dépôts distincts au sein de l'organisation GitHub [`melko-energie-internship`](https://github.com/melko-energie-internship) *(voir le [README global de l'organisation](https://github.com/melko-energie-internship))* :

| Dépôt | Rôle | Lien |
| :--- | :--- | :--- |
| **`melko-dossiers-api`** | API FastAPI, console web `/`, tests `pytest`, `Dockerfile` non-root, CI/CD | *(ce dépôt)* |
| **`melko-k8s`** | Manifestes Kubernetes Kustomize (`base`, `kind` local, `eks` production) | [`melko-energie-internship/melko-k8s`](https://github.com/melko-energie-internship/melko-k8s) |
| **`melko-infra`** | Infrastructure AWS en Terraform (VPC, ECR, EKS, IRSA, OIDC) | [`melko-energie-internship/melko-infra`](https://github.com/melko-energie-internship/melko-infra) |

---

## Architecture globale

![Architecture Cloud, Kubernetes et DevSecOps — Melko Énergie](docs/melko-platform-architecture.png)

---

## Fonctionnalités & Endpoints

L'API s'appuie sur un stockage en mémoire thread-safe pré-rempli avec des dossiers d'exemple (pas de base de données requise pour ce prototype).

| Méthode | Endpoint | Description | Code retour |
| :--- | :--- | :--- | :--- |
| `GET` | `/healthz` | Sonde de vivacité (liveness) | `200` (`{"status": "ok"}`) |
| `GET` | `/readyz` | Sonde de disponibilité (readiness) | `200` (`{"status": "ready"}`) |
| `GET` | `/api/v1/dossiers` | Liste des dossiers (filtre optionnel `?statut=...`) | `200` |
| `GET` | `/api/v1/dossiers/{id}` | Détail d'un dossier | `200` / `404` |
| `POST` | `/api/v1/dossiers` | Création avec validation Pydantic et calcul d'impact | `201` / `422` |
| `PATCH` | `/api/v1/dossiers/{id}/statut` | Mise à jour du statut réglementaire | `200` / `404` / `422` |

### Modèle d'un dossier

- `id` : identifiant court (8 caractères hexadécimaux)
- `client` : nom du client ou maître d'ouvrage
- `type_dossier` : `CEE` | `AUDIT_REGLEMENTAIRE` | `RENOVATION_THERMIQUE`
- `statut` : `EN_ATTENTE` | `EN_INSTRUCTION` | `CONFORME`
- `surface_m2` : surface en m² (`float > 0`)
- `dpe_actuel` : classe DPE avant travaux (`A` à `G`)
- `economie_estimee_kwh` : estimation calculée automatiquement selon `surface_m2`, `dpe_actuel` et `type_dossier`
- `co2_evite_kg` : émissions de CO₂ évitées estimées automatiquement

La console web de suivi est disponible sur `/` et la documentation interactive Swagger / OpenAPI sur `/docs` et `/redoc`.

![Console web Melko Énergie](https://raw.githubusercontent.com/melko-energie-internship/.github/main/assets/demo-alb-dashboard.png)
![Swagger OpenAPI Melko Énergie](https://raw.githubusercontent.com/melko-energie-internship/.github/main/assets/demo-openapi-docs.png)

---

## Lancer le projet en local

### 1. En environnement Python (tests, lint et serveur)

```bash
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt -r requirements-dev.txt

# Vérification du lint
ruff check .

# Exécution des tests
pytest -v

# Lancement du serveur de développement
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Avec Docker (image de production non-root)

```bash
# Construction de l'image taggée pour kind / local
docker build -t melko-dossiers-api:1.0.0 .

# Exécution du conteneur sur le port 8000
docker run --rm -p 8000:8000 --name melko-api melko-dossiers-api:1.0.0
```

### 3. Exemples de requêtes `curl`

```bash
# Vérifier les sondes de santé
curl -s http://localhost:8000/healthz
curl -s http://localhost:8000/readyz

# Lister les dossiers pré-remplis
curl -s http://localhost:8000/api/v1/dossiers | python3 -m json.tool

# Créer un nouveau dossier (calcul automatique kWh et CO2)
curl -s -X POST http://localhost:8000/api/v1/dossiers \
  -H "Content-Type: application/json" \
  -d '{
    "client": "Copropriété Voltaire",
    "type_dossier": "CEE",
    "surface_m2": 1200,
    "dpe_actuel": "F"
  }' | python3 -m json.tool

# Mettre à jour le statut d'un dossier (remplacer <id>)
curl -s -X PATCH http://localhost:8000/api/v1/dossiers/<id>/statut \
  -H "Content-Type: application/json" \
  -d '{"statut": "CONFORME"}' | python3 -m json.tool
```

---

## Pipeline CI/CD (GitHub Actions)

Les workflows sont séparés en deux fichiers pour isoler l'intégration continue du déploiement vers AWS :

1. **CI — [`.github/workflows/ci.yml`](.github/workflows/ci.yml)** (déclenché sur tout `push` et `pull_request` vers `main`) :
   - **Job `test`** : installe Python 3.12, vérifie la qualité de code avec **Ruff** (`ruff check .`), puis exécute la suite **`pytest -v`**.
   - **Job `build-and-scan`** (`needs: test`) : construit l'image Docker taggée avec `${{ github.sha }}`, puis exécute **Trivy** (`aquasecurity/trivy-action`) en bloquant le pipeline (`exit-code: 1`) sur toute vulnérabilité `HIGH` ou `CRITICAL` disposant d'un correctif (`ignore-unfixed: true`).
2. **CD — [`.github/workflows/cd.yml`](.github/workflows/cd.yml)** (séparé, déclenché via `workflow_dispatch` par défaut) :
   - **Job `push-ecr`** : s'authentifie auprès d'AWS via **OIDC** (`aws-actions/configure-aws-credentials`, sans clé IAM statique) puis pousse l'image vers le dépôt Amazon ECR `melko-dossiers-api` avec le tag immuable du commit SHA (`${{ github.sha }}`).
   - Le déclenchement automatique (`workflow_run` après succès de la CI sur `main`) est prêt et commenté dans le fichier afin de pouvoir être activé dès que l'infrastructure [`melko-infra`](https://github.com/melko-energie-internship/melko-infra) est provisionnée.

### Configuration requise sur GitHub (pour le workflow `cd.yml`)

- **Secret** `AWS_ROLE_ARN` : ARN du rôle IAM OIDC provisionné par [`melko-infra`](https://github.com/melko-energie-internship/melko-infra).
- **Variable** (optionnelle) `AWS_REGION` : région AWS du registre ECR (par défaut `eu-west-3`).

---

## Choix techniques et axes d'amélioration

### Choix techniques
- **FastAPI + Pydantic v2** : validation stricte des entrées (`422` automatique), contrat OpenAPI natif et démarrage rapide adapté aux conteneurs Kubernetes.
- **Image Docker multi-stage `python:3.12-slim` non-root** : séparation entre la phase de build (`/opt/venv`) et l'image runtime sans outils de compilation, exécutée sous `appuser` (UID `10001`) avec `PYTHONDONTWRITEBYTECODE=1` pour être compatible avec `readOnlyRootFilesystem: true` dans Kubernetes.
- **Sécurité CI/CD** : scan de vulnérabilités Trivy systématique avant tout push, permissions GitHub minimales (`id-token: write` limité au seul job `push-ecr`) et authentification AWS sans secrets statiques via OIDC.

### Ce que j'améliorerais pour la production
- **Persistance** : remplacer le store en mémoire par PostgreSQL (ex. Amazon RDS) avec migrations Alembic et `readinessProbe` vérifiant la connectivité base de données.
- **Observabilité** : exposer des métriques Prometheus (`/metrics`), des logs structurés JSON avec `correlation_id` et du tracing distribué OpenTelemetry.
- **Sécurité applicative** : ajouter une authentification JWT / OAuth2 (OIDC), du rate-limiting et le stockage sécurisé des pièces justificatives CEE sur S3 chiffré KMS.
- **Déploiement continu** : déclencher une mise à jour GitOps automatique du tag d'image dans [`melko-k8s`](https://github.com/melko-energie-internship/melko-k8s) via ArgoCD ou une Pull Request automatisée après le push ECR.

