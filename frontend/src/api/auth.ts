import { apiRequest } from './client'

export interface AuthUser {
  id: string
  email: string
  email_verified: boolean
  created_at: string
}

export interface Credentials {
  email: string
  password: string
}

interface AuthResponse {
  user: AuthUser
  csrf_token: string
}

interface CsrfResponse {
  csrf_token: string
}

export interface RegistrationStatus {
  registration_available: boolean
}

export async function getCsrfToken(): Promise<string> {
  // Fetch a fresh token before each state-changing request so a long-open tab
  // cannot keep using an expired CSRF cookie.
  const response = await apiRequest<CsrfResponse>('/auth/csrf')
  return response.csrf_token
}

export async function getCurrentUser(): Promise<AuthUser> {
  return apiRequest<AuthUser>('/auth/me')
}

export async function getRegistrationStatus(): Promise<RegistrationStatus> {
  return apiRequest<RegistrationStatus>('/auth/registration-status')
}

export async function login(credentials: Credentials): Promise<AuthUser> {
  const token = await getCsrfToken()
  const response = await apiRequest<AuthResponse>('/auth/login', {
    method: 'POST',
    headers: { 'X-CSRF-Token': token },
    body: JSON.stringify(credentials),
  })
  return response.user
}

export async function register(credentials: Credentials): Promise<AuthUser> {
  const token = await getCsrfToken()
  const response = await apiRequest<AuthResponse>('/auth/register', {
    method: 'POST',
    headers: { 'X-CSRF-Token': token },
    body: JSON.stringify(credentials),
  })
  return response.user
}

export async function logout(): Promise<void> {
  const token = await getCsrfToken()
  await apiRequest<void>('/auth/logout', {
    method: 'POST',
    headers: { 'X-CSRF-Token': token },
  })
}

export async function changePassword(currentPassword: string, newPassword: string): Promise<void> {
  const token = await getCsrfToken()
  await apiRequest<void>('/auth/change-password', {
    method: 'POST',
    headers: { 'X-CSRF-Token': token },
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  })
}

export async function deleteAccount(currentPassword: string): Promise<void> {
  const token = await getCsrfToken()
  await apiRequest<void>('/auth/account', {
    method: 'DELETE',
    headers: { 'X-CSRF-Token': token },
    body: JSON.stringify({ current_password: currentPassword, confirm: true }),
  })
}

export async function getRecoveryStatus(): Promise<{ available: boolean }> {
  return apiRequest('/auth/recovery-status')
}

export async function requestEmailVerification(currentPassword: string): Promise<void> {
  const token = await getCsrfToken()
  await apiRequest('/auth/request-email-verification', {
    method: 'POST',
    headers: { 'X-CSRF-Token': token },
    body: JSON.stringify({ current_password: currentPassword }),
  })
}

export async function verifyEmail(code: string): Promise<AuthUser> {
  const token = await getCsrfToken()
  return apiRequest('/auth/verify-email', {
    method: 'POST',
    headers: { 'X-CSRF-Token': token },
    body: JSON.stringify({ token: code }),
  })
}

export async function requestPasswordReset(email: string): Promise<void> {
  const token = await getCsrfToken()
  await apiRequest('/auth/forgot-password', {
    method: 'POST',
    headers: { 'X-CSRF-Token': token },
    body: JSON.stringify({ email }),
  })
}

export async function resetPassword(code: string, newPassword: string): Promise<void> {
  const token = await getCsrfToken()
  await apiRequest('/auth/reset-password', {
    method: 'POST',
    headers: { 'X-CSRF-Token': token },
    body: JSON.stringify({ token: code, new_password: newPassword }),
  })
}
