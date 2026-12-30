/**
 * Google Identity Services: the script that draws Google's sign-in button and returns an ID token.
 * https://developers.google.com/identity/gsi/web/reference/js-reference
 */
const SCRIPT_URL = 'https://accounts.google.com/gsi/client'

/** Google draws its button no wider than this. */
export const MAX_BUTTON_WIDTH = 400

export interface GoogleId {
  initialize(config: {
    client_id: string
    callback: (response: { credential: string }) => void
  }): void
  renderButton(parent: HTMLElement, options: Record<string, string>): void
}

declare global {
  interface Window {
    google?: { accounts: { id: GoogleId } }
  }
}

export const googleClientId = () => import.meta.env.VITE_GOOGLE_CLIENT_ID?.trim() ?? ''

let ready: Promise<GoogleId> | undefined
let receiveToken: ((idToken: string) => void) | undefined

/** Google keeps one callback for the whole page, so it is set up once and passes tokens on. */
function loadGoogle(): Promise<GoogleId> {
  ready ??= loadScript()
    .then((google) => {
      google.initialize({
        client_id: googleClientId(),
        callback: ({ credential }) => receiveToken?.(credential),
      })
      return google
    })
    .catch((cause: unknown) => {
      // Lets the next page try again.
      ready = undefined
      throw cause
    })
  return ready
}

function loadScript(): Promise<GoogleId> {
  return new Promise((resolve, reject) => {
    const script = document.createElement('script')
    const fail = () => {
      script.remove()
      reject(new Error('Google sign-in could not load.'))
    }
    script.src = SCRIPT_URL
    script.async = true
    script.onload = () => (window.google ? resolve(window.google.accounts.id) : fail())
    script.onerror = fail
    document.head.append(script)
  })
}

/** Draws the button in `parent`. The latest button drawn receives the ID token. */
export async function drawGoogleButton(
  parent: HTMLElement,
  width: number,
  onToken: (idToken: string) => void,
) {
  const google = await loadGoogle()
  receiveToken = onToken
  parent.replaceChildren()
  google.renderButton(parent, {
    type: 'standard',
    theme: 'outline_dark',
    size: 'large',
    text: 'continue_with',
    shape: 'rectangular',
    logo_alignment: 'center',
    width: String(width),
  })
}
