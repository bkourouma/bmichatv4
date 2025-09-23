import React, { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { SparklesIcon, EyeIcon, EyeSlashIcon } from '@heroicons/react/24/outline'
import toast from 'react-hot-toast'
import { adminApi, tenantAdminApi, handleApiError, isApiError } from '@/lib/api'

interface LoginFormData {
  username: string
  password: string
  tenant?: string
}

interface DemoAccount {
  id: string
  label: string
  description: string
  username: string
  password: string
  tenant?: string
  isAdmin: boolean
}

const demoAccounts: DemoAccount[] = [
  {
    id: 'admin',
    label: 'System Admin',
    description: 'Full platform access',
    username: 'admin',
    password: 'Admin123!',
    isAdmin: true,
  },
  {
    id: 'imhotep',
    label: 'Imhotep Academy',
    description: 'Tenant admin access',
    username: 'imhotep.admin',
    password: 'Imhotep123!',
    tenant: 'imhotep',
    isAdmin: false,
  },
  {
    id: 'exco',
    label: 'Exco ECA',
    description: 'Tenant admin access',
    username: 'exco.admin',
    password: 'Exco123!',
    tenant: 'exco',
    isAdmin: false,
  },
]

const Login: React.FC = () => {
  const navigate = useNavigate()
  const [formData, setFormData] = useState<LoginFormData>({
    username: 'admin',
    password: 'Admin123!',
  })
  const [showPassword, setShowPassword] = useState(false)
  const [loginType, setLoginType] = useState<'admin' | 'tenant'>('admin')

  // Admin login mutation
  const adminLoginMutation = useMutation({
    mutationFn: async (data: { username: string; password: string }) => {
      return await adminApi.login(data.username, data.password)
    },
    onSuccess: (data) => {
      localStorage.setItem('auth_token', data.access_token)
      localStorage.setItem('user_role', 'admin')
      toast.success('Connexion admin reussie')
      navigate('/dashboard')
    },
    onError: (error: any) => {
      const message = isApiError(error) ? handleApiError(error) : error?.message || 'Echec de la connexion administrateur'
      toast.error(message)
      console.error('Admin login failed:', error)
    },
  })

  // Tenant admin login mutation
  const tenantLoginMutation = useMutation({
    mutationFn: async (data: { tenant: string; username: string; password: string }) => {
      return await tenantAdminApi.login(data.tenant, data.username, data.password)
    },
    onSuccess: (data, variables) => {
      localStorage.setItem('auth_token', data.access_token)
      localStorage.setItem('user_role', 'tenant_admin')
      if (variables?.tenant) {
        localStorage.setItem('tenant_slug', variables.tenant)
      }
      toast.success('Connexion locataire reussie')
      navigate('/dashboard')
    },
    onError: (error: any) => {
      const message = isApiError(error) ? handleApiError(error) : error?.message || 'Echec de la connexion locataire'
      toast.error(message)
      console.error('Tenant login failed:', error)
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    
    if (loginType === 'admin') {
      adminLoginMutation.mutate({
        username: formData.username,
        password: formData.password,
      })
    } else {
      if (!formData.tenant) {
        alert('Please enter tenant slug')
        return
      }
      tenantLoginMutation.mutate({
        tenant: formData.tenant,
        username: formData.username,
        password: formData.password,
      })
    }
  }

  const handleDemoLogin = (account: DemoAccount) => {
    setFormData({
      username: account.username,
      password: account.password,
      tenant: account.tenant,
    })
    setLoginType(account.isAdmin ? 'admin' : 'tenant')
  }

  const isLoading = adminLoginMutation.isPending || tenantLoginMutation.isPending

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 to-primary-100 flex items-center justify-center py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full space-y-8">
        {/* Header */}
        <div className="text-center">
          <div className="flex justify-center">
            <div className="flex items-center justify-center w-16 h-16 bg-primary-600 rounded-xl shadow-lg">
              <SparklesIcon className="w-8 h-8 text-white" />
            </div>
          </div>
          <h2 className="mt-6 text-3xl font-bold text-gray-900">Chat360</h2>
          <p className="mt-2 text-sm text-gray-600">Assistant IA - Connexion</p>
        </div>

        {/* Login Form */}
        <div className="bg-white rounded-xl shadow-lg p-8">
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Login Type Toggle */}
            <div className="flex rounded-lg bg-gray-100 p-1">
              <button
                type="button"
                onClick={() => setLoginType('admin')}
                className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors ${
                  loginType === 'admin'
                    ? 'bg-white text-primary-600 shadow-sm'
                    : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                System Admin
              </button>
              <button
                type="button"
                onClick={() => setLoginType('tenant')}
                className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors ${
                  loginType === 'tenant'
                    ? 'bg-white text-primary-600 shadow-sm'
                    : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                Tenant Admin
              </button>
            </div>

            {/* Tenant Field (for tenant login) */}
            {loginType === 'tenant' && (
              <div>
                <label htmlFor="tenant" className="block text-sm font-medium text-gray-700 mb-2">
                  Tenant
                </label>
                <input
                  id="tenant"
                  type="text"
                  value={formData.tenant || ''}
                  onChange={(e) => setFormData({ ...formData, tenant: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                  placeholder="Tenant slug (e.g., imhotep)"
                  required
                />
              </div>
            )}

            {/* Username */}
            <div>
              <label htmlFor="username" className="block text-sm font-medium text-gray-700 mb-2">
                Nom d'utilisateur
              </label>
              <input
                id="username"
                type="text"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                required
              />
            </div>

            {/* Password */}
            <div>
              <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-2">
                Mot de passe
              </label>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  className="w-full px-3 py-2 pr-10 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 pr-3 flex items-center"
                >
                  {showPassword ? (
                    <EyeSlashIcon className="h-5 w-5 text-gray-400" />
                  ) : (
                    <EyeIcon className="h-5 w-5 text-gray-400" />
                  )}
                </button>
              </div>
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={isLoading}
              className="w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading ? 'Connexion...' : 'Se connecter'}
            </button>
          </form>

          {/* Demo Accounts */}
          <div className="mt-8 pt-6 border-t border-gray-200">
            <h3 className="text-sm font-medium text-gray-700 mb-4">Comptes de démonstration</h3>
            <div className="space-y-2">
              {demoAccounts.map((account) => (
                <button
                  key={account.id}
                  onClick={() => handleDemoLogin(account)}
                  className="w-full text-left p-3 rounded-lg border border-gray-200 hover:border-primary-300 hover:bg-primary-50 transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="font-medium text-gray-900">{account.label}</div>
                      <div className="text-sm text-gray-500">{account.description}</div>
                    </div>
                    <div className="text-xs text-gray-400">
                      {account.isAdmin ? '👑' : '🏢'}
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Login





