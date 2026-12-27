import { ref } from 'vue'
import {
  getCurrentUser,
  login as loginRequest,
  logout as logoutRequest,
  register as registerRequest,
  type AuthUser,
  type Credentials,
} from './api/auth'

export const currentUser = ref<AuthUser | null>(null)
export const authInitialized = ref(false)

let initialization: Promise<void> | null = null

export function initializeAuth(): Promise<void> {
  if (authInitialized.value) return Promise.resolve()
  if (!initialization) {
    initialization = getCurrentUser()
      .then((user) => {
        currentUser.value = user
      })
      .catch(() => {
        currentUser.value = null
      })
      .finally(() => {
        authInitialized.value = true
        initialization = null
      })
  }
  return initialization
}

export async function signIn(credentials: Credentials): Promise<void> {
  currentUser.value = await loginRequest(credentials)
  authInitialized.value = true
}

export async function signUp(credentials: Credentials): Promise<void> {
  currentUser.value = await registerRequest(credentials)
  authInitialized.value = true
}

export async function signOut(): Promise<void> {
  await logoutRequest()
  currentUser.value = null
  authInitialized.value = true
}

// Used after successful credential changes and account deletion, when the
// server has already invalidated every session and cleared the cookies.
export function clearLocalAuth(): void {
  currentUser.value = null
  authInitialized.value = true
}
