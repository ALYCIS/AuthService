# Configuration de l'authentification Google OAuth

Ce document explique comment configurer et utiliser l'authentification Google OAuth dans le service d'authentification.

## Prérequis

Avant de pouvoir utiliser l'authentification Google, vous devez créer un projet dans la console Google Cloud et configurer les identifiants OAuth 2.0.

### 1. Créer un projet Google Cloud

1. Accédez à la [Console Google Cloud](https://console.cloud.google.com/)
2. Créez un nouveau projet ou sélectionnez un projet existant
3. Activez l'API Google+ pour votre projet

### 2. Configurer les identifiants OAuth 2.0

1. Dans la console Google Cloud, accédez à "APIs & Services" > "Credentials"
2. Cliquez sur "Create Credentials" et sélectionnez "OAuth client ID"
3. Sélectionnez "Web application" comme type d'application
4. Donnez un nom à votre client OAuth
5. Ajoutez les URIs de redirection autorisés (par exemple, `http://localhost:8000/api/v1/auth/google/callback`)
6. Cliquez sur "Create"
7. Notez le Client ID et le Client Secret qui vous sont fournis

### 3. Configurer les variables d'environnement

Créez un fichier `.env` à la racine du projet avec les variables suivantes :

```
AUTH_GOOGLE_CLIENT_ID=votre_client_id_google
AUTH_GOOGLE_CLIENT_SECRET=votre_client_secret_google
AUTH_GOOGLE_REDIRECT_URI=http://votre-domaine.com/api/v1/auth/google/callback
```

## Utilisation de l'authentification Google

Le service d'authentification expose les endpoints suivants pour l'authentification Google :

### 1. Initialiser l'authentification Google

```
POST /api/v1/auth/google/auth
```

**Corps de la requête :**
```json
{
  "redirect_uri": "https://votre-site.com/callback",
  "state": "https://votre-site.com/callback|some-state-data"
}
```

**Réponse :**
```json
{
  "auth_url": "https://accounts.google.com/o/oauth2/auth?client_id=..."
}
```

### 2. Callback de Google

```
GET /api/v1/auth/google/callback
```

Cet endpoint est appelé par Google après l'authentification de l'utilisateur. Il redirige vers l'URI de redirection spécifiée avec le code d'autorisation.

### 3. Échanger le code contre un token

```
POST /api/v1/auth/google/token
```

**Corps de la requête :**
```json
{
  "code": "code_autorisation_google",
  "state": "https://votre-site.com/callback|some-state-data"
}
```

**Réponse :**
```json
{
  "access_token": "jwt_token",
  "token_type": "bearer",
  "expires_in": 3600,
  "refresh_token": "refresh_token",
  "user_info": {
    "id": 1,
    "username": "user",
    "email": "user@example.com",
    "is_active": true,
    "is_superuser": false,
    "google_id": "google_sub_id"
  }
}
```

### 4. Vérifier un ID token Google

```
POST /api/v1/auth/google/token/verify
```

**Corps de la requête :**
```json
{
  "id_token": "google_id_token"
}
```

**Réponse :**
```json
{
  "valid": true,
  "user_info": {
    "sub": "google_sub_id",
    "email": "user@example.com",
    "name": "User Name",
    ...
  }
}
```

## Exemple d'intégration côté client

Voici un exemple de code JavaScript pour intégrer l'authentification Google dans votre site web :

```javascript
// Étape 1 : Initialiser l'authentification Google
async function initiateGoogleAuth() {
  const response = await fetch('http://votre-service.com/api/v1/auth/google/auth', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      redirect_uri: 'https://votre-site.com/callback',
      state: 'https://votre-site.com/callback|some-state-data'
    })
  });
  
  const data = await response.json();
  // Rediriger l'utilisateur vers l'URL d'authentification Google
  window.location.href = data.auth_url;
}

// Étape 2 : Échanger le code contre un token (dans la page de callback)
async function exchangeCodeForToken(code, state) {
  const response = await fetch('http://votre-service.com/api/v1/auth/google/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ code, state })
  });
  
  const data = await response.json();
  // Stocker le token JWT et les informations utilisateur
  localStorage.setItem('token', data.access_token);
  localStorage.setItem('user', JSON.stringify(data.user_info));
  
  // Rediriger vers la page d'accueil
  window.location.href = '/';
}

// Utilisation du token pour les requêtes API
async function fetchProtectedResource() {
  const token = localStorage.getItem('token');
  const response = await fetch('http://votre-service.com/api/v1/users/me', {
    headers: { 'Authorization': `Bearer ${token}` }
  });
  
  return await response.json();
}
```
