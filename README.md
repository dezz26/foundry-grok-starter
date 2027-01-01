# Foundry Grok Starter

Run Grok on Azure with no stored keys and no public model endpoint. One script deploys the network, the model and a small web app.

Many AI samples start with an API key in a settings file and a model that anyone on the internet can reach. This one starts locked down.

## What you get

```
browser -> Container App -> private endpoint -> Grok on Microsoft Foundry
               |
        managed identity (no keys)
```

- **No keys.** The app signs in with a managed identity. Key access to the model is turned off.
- **Private model.** The Foundry resource has public access off. The app reaches it through a private endpoint.
- **Least access.** The identity can call models and pull its own image, and nothing else.
- **Private by default.** The app stays inside the virtual network unless you set up Microsoft Entra sign-in.
- **Cost guards.** The app scales to zero, limits question and answer length, and caps the number of replicas.
- **Private logs.** Questions and answers are never written to the app's logs.

## Before you start

- Azure CLI, signed in with `az login`
- Permission to create resources and role assignments in the subscription
- Quota for `grok-4.7` in your region. [Check availability](https://learn.microsoft.com/azure/foundry/foundry-models/how-to/use-foundry-models-grok)

This creates billable resources, including a private endpoint and a container registry that cost money while idle.

### Choose private or public first

Azure cannot switch a Container Apps environment between private and public later. To change it, you delete the environment and deploy again.

- **Private (default).** You can open the app only from the virtual network or a network connected to it. You also need private DNS for the app's address.
- **Public with sign-in.** Create an Entra app registration, turn on ID tokens, and set `ENTRA_CLIENT_ID` to its client ID before you deploy. Afterwards, add `https://<app address>/.auth/login/aad/callback` as a web redirect URI. To limit who can sign in, turn on **Assignment required** for the enterprise application.

## Deploy

```
scripts/deploy.sh rg-grok-starter eastus2
```

The script shows your subscription, asks before it creates anything, and prints the app address at the end.

## Run it on your computer

The deployed model is private, so local runs need a Foundry resource that your computer can reach. Your account needs the Cognitive Services User role on it. Run these one at a time:

```
pip install -r requirements.txt
```

```
export AZURE_ENDPOINT=https://<resource>.services.ai.azure.com
```

```
export DEPLOYMENT_NAME=grok
```

```
uvicorn app.main:app --reload
```

## Remove it

This deletes the whole resource group and everything in it:

```
az group delete --name rg-grok-starter
```

Azure keeps a deleted Foundry resource for a while in a recoverable state. Purge it if you want to reuse the same name.

## What is where

| Path | Purpose |
|---|---|
| `infra/network.bicep` | Virtual network and security rules |
| `infra/foundry.bicep` | Model, private endpoint, DNS and access |
| `infra/app.bicep` | Registry, app and sign-in |
| `app/main.py` | Web app and the Grok call |
| `tests/` | App tests, and checks on the compiled templates |

## Limits

- The container registry accepts signed-in connections over the internet. Making it private needs the Premium tier.
- Microsoft's network still carries sign-in and platform traffic. Outbound traffic is not filtered.
- Logs are kept for 30 days.

## License

MIT
