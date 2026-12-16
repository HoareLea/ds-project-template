# Sign-in and API access on Azure Container Apps

Use built-in Container Apps authentication (Easy Auth) with Microsoft Entra ID.
Use **HLE Data Science Apps** for employee-facing web apps once IT confirms
it for this purpose. Use a separate registration for service APIs.

| What are we protecting? | Default |
| --- | --- |
| Streamlit app for employees | Browser sign-in with company accounts. IT assigns the approved employee group to the enterprise application. |
| FastAPI called from code | Employees sign in from their script or notebook. Azure services use a managed identity. Both send a token to the same API. |

Use the approved network route for the app or API. On a public Container
Apps environment, external ingress makes the endpoint reachable over the
internet. Sign-in still controls who can use it. If company policy calls for
private access, ask IT for the approved environment and network route. An app's
**internal** ingress option limits calls to the same Container Apps environment.
That setting alone gives employee browsers and VM clients no route in. Run the
checks below over the actual network path callers will use. [Ingress options][ingress]

## Streamlit app for employees

### 1. Add the app URL in Entra

Use **HLE Data Science Apps** for the usual employee audience. Take the app's
final HTTPS browser URL and append `/.auth/login/aad/callback`. Use the custom
hostname if that is where employees sign in. Add this entry under **App
registrations → Authentication → Web** if you have permission. Otherwise,
send this request:

> Please add **[HTTPS app URL]/.auth/login/aad/callback** as a Web redirect URI
> on **HLE Data Science Apps**.

The existing employee group assignment applies to every app that uses the
registration. Arrange access to the approved client credential if needed.
For an app that needs a different audience or access policy, ask IT for a
separate single-tenant registration and the appropriate group assignment.
[Enterprise app assignment][assignment]

### 2. Set up sign-in on the Container App

1. Use the final browser URL for the redirect URI, including the custom
   hostname when used. Open **Container App → Authentication → Add identity
   provider → Microsoft** and select **HLE Data Science Apps**.
   If entering the registration manually, use its client ID, the approved
   credential and issuer `https://login.microsoftonline.com/<TENANT_ID>/v2.0`.
   Use **Require authentication**, redirect to Microsoft sign-in, and HTTPS-only
   ingress. Store any required provider secret in Container Apps secrets or use
   the approved Key Vault integration.
2. On a test app, open the URL in a private browser window and sign in with a
   regular employee account. Complete a representative action and check that
   Streamlit's session reconnects after a refresh. Confirm that a guest or
   unassigned account cannot reach the app. Test the final hostname.
3. Employees sign in with their usual company account. For an existing app
   that uses Streamlit Authenticator, remove its separate login and retire any
   app-specific passwords once company sign-in works. If the old code uses
   login state for app behaviour, check that workflow during the pilot.
   Keep identity details out of PostHog. The existing anonymous session IDs
   are sufficient for usage tracking.

[Configure Container Apps sign-in][entra] · [Container Apps authentication][auth]

## FastAPI for employee scripts and service callers

Use one Entra registration for an API whose routes share an access policy.
Use separate registrations for APIs with different caller lists. Employee
scripts and Azure workloads call the same HTTPS endpoints with bearer tokens
issued for that API.

| Who calls it? | What IT sets up |
| --- | --- |
| **Employee script or notebook** | The approved Python client registration requests the delegated scope `access_as_user` on behalf of the signed-in employee. The employee must be in the assigned group. |
| **Azure service or scheduled job** | The workload requests a token using its managed identity. IT assigns the application role `Api.Invoke` to that identity. |

These permissions grant API-wide access. Reuse the team’s Python client
registration where IT has granted it the API’s delegated scope.

### 1. Identify the callers and ask IT to set up access

For a calling Container App, open **Identity → System assigned**, enable the
identity and copy its **Object (principal) ID**. Include those IDs and the
employee group in the IT request.

> Please create a single-tenant Entra registration for **[API name and
> environment]**, running at **[HTTPS URL]**. Require assignment on the API
> enterprise application and assign **[employee group]** for access from
> scripts. Add a delegated permission named `access_as_user` and grant it
> to our approved employee Python client. If we need a new Python client,
> please set it up for interactive MSAL sign-in with the mobile and desktop
> redirect URI `http://localhost`.
>
> For automated calls, please add an application-only role named
> `Api.Invoke` and grant it directly to **[service names and principal IDs]**.
>
> Please send back the **tenant ID**, **API client ID**, **API Application ID
> URI**, **expected token audience**, **Python client ID**, and the approved
> credential setup for the Container Apps Microsoft provider.

| Value from IT | Where it goes |
| --- | --- |
| **API client ID** | Microsoft provider settings on the API Container App |
| **API Application ID URI** | Prefix of the scope requested by either caller, usually `api://<API_CLIENT_ID>` |
| **Python client ID** | MSAL configuration in the employee script |

[Delegated permissions][delegated] · [Service permissions][roles]

### 2. Set up authentication and permissions on the API

1. In Azure Portal, open the **API Container App → Authentication → Add
   identity provider → Microsoft**. Select the API registration. If entering
   it manually, use the API client ID, the approved provider credential
   settings and issuer `https://login.microsoftonline.com/<TENANT_ID>/v2.0`.
   Use the API audience IT confirmed. Choose **Require authentication** and
   **Return HTTP 401** for unauthenticated requests.
2. Add a FastAPI dependency to the protected routes. Read the validated
   claims in the platform's `X-MS-CLIENT-PRINCIPAL` header and allow either an
   employee token with `access_as_user` in its delegated scopes or an
   application token with `Api.Invoke` in its roles. Azure may map claim names
   in that header, so check how they arrive in your deployment. Return
   **403** when an authenticated caller lacks the expected permission. Use
   these claims only behind the protected Container Apps ingress.
3. Try the Python calls below from an approved workstation and an approved
   service. Both should succeed. Call the same URL without an authorization
   header and expect **401**. Confirm a token for another API and calls from
   unassigned identities are rejected. For an existing open API, migrate
   its callers in a test environment before switching production over.

[Container Apps configuration and role checks][entra] · [Platform-provided claims][auth] · [Entra token claims][claim-validation]

### 3. Call the API from code

For an employee script, add `msal` and `requests` to the caller's Python
environment. Replace the IDs with the values from IT. MSAL opens a company
sign-in prompt, then Python sends the API request.

```python
from msal import PublicClientApplication

client = PublicClientApplication(
    "<EMPLOYEE_SCRIPT_CLIENT_ID>",
    authority="https://login.microsoftonline.com/<TENANT_ID>",
)
result = client.acquire_token_interactive(
    scopes=["api://<API_CLIENT_ID>/access_as_user"]
)
if "access_token" not in result:
    raise RuntimeError(result.get("error", "Sign-in failed"))
token = result["access_token"]
```

For an Azure service with a system-assigned identity, add `azure-identity`
and `requests` to the caller's environment. Run this on the Azure resource
whose identity IT approved. Keep the credential available for reuse.

```python
from azure.identity import ManagedIdentityCredential

credential = ManagedIdentityCredential()
token = credential.get_token("api://<API_CLIENT_ID>/.default").token
```

If IT gave you an API Application ID URI other than `api://<API_CLIENT_ID>`,
use that URI before the `/access_as_user` or `/.default` suffix. With either
token, send the same HTTP request to the API’s HTTPS address. Use the route
you want to test. The generated FastAPI starter has a `GET /` route.

```python
import requests

response = requests.get(
    "https://<API_HOST>/",
    headers={"Authorization": f"Bearer {token}"},
    timeout=30,
)
response.raise_for_status()
```

[MSAL sign-in for Python][msal] · [Azure Identity client][managed-identity]

[assignment]: https://learn.microsoft.com/en-us/entra/identity-platform/howto-restrict-your-app-to-a-set-of-users
[auth]: https://learn.microsoft.com/en-us/azure/container-apps/authentication
[entra]: https://learn.microsoft.com/en-us/azure/container-apps/authentication-entra
[ingress]: https://learn.microsoft.com/en-us/azure/container-apps/ingress-overview
[roles]: https://learn.microsoft.com/en-us/entra/identity-platform/howto-add-app-roles-in-apps
[managed-identity]: https://learn.microsoft.com/en-us/python/api/azure-identity/azure.identity.managedidentitycredential
[delegated]: https://learn.microsoft.com/en-us/entra/identity-platform/quickstart-configure-app-expose-web-apis
[claim-validation]: https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation
[msal]: https://learn.microsoft.com/en-us/entra/msal/python/getting-started/acquiring-tokens
