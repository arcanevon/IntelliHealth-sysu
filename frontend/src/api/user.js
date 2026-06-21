import api from './index'

export function getCurrentUser() {
  return api.get('/users/me')
}

export function updateCurrentUser(payload) {
  return api.put('/users/me', payload)
}
