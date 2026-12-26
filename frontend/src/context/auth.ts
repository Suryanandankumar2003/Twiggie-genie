import type { EndReason } from '../api/session'
import type { Account, ChangePasswordInput, LoginInput, RegisterInput } from '../types/account'
import { createRequiredContext } from './createRequiredContext'

export interface Auth {
  /** null: nobody is logged in. */
  user: Account | null
  /** One-time greeting after successful sign-in or account creation. */
  welcome: { kind: 'new' | 'back'; name: string | null } | null
  clearWelcome: () => void
  /** Why the last session ended, if one did. */
  ended: EndReason | null
  login: (input: LoginInput) => Promise<void>
  changePassword: (input: ChangePasswordInput) => Promise<void>
  register: (input: RegisterInput) => Promise<void>
  logout: () => Promise<void>
}

export const [AuthContext, useAuth] = createRequiredContext<Auth>('useAuth')
