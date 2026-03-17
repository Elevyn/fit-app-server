// Configuración por defecto para desarrollo local
// En producción, estas variables deben estar en un archivo .env

module.exports = {
  // Database Configuration
  DB_HOST: process.env.DB_HOST || 'localhost',
  DB_USER: process.env.DB_USER || 'root',
  DB_PASSWORD: process.env.DB_PASSWORD || '',
  DB_DATABASE: process.env.DB_DATABASE || 'fitness',

  // JWT Secret
  JWT_SECRET: process.env.JWT_SECRET || 'your_jwt_secret_key_here_change_in_production',

  // Mandrill API Key (para emails)
  MANDRILL_API_KEY: process.env.MANDRILL_API_KEY || 'your_mandrill_api_key_here',

  // Stripe Configuration
  STRIPE_SECRET_KEY: process.env.STRIPE_SECRET_KEY || 'your_stripe_secret_key_here',
  STRIPE_WEBHOOK_SECRET: process.env.STRIPE_WEBHOOK_SECRET || 'your_stripe_webhook_secret_here',
  CLIENT_URL: process.env.CLIENT_URL || 'http://localhost:3000',

  // Email Configuration
  EMAIL_USER: process.env.EMAIL_USER || 'your_email@example.com',
  EMAIL_PASS: process.env.EMAIL_PASS || 'your_email_password',

  // Microsoft OAuth
  MICROSOFT_CLIENT_ID: process.env.MICROSOFT_CLIENT_ID || 'your_microsoft_client_id',
  MICROSOFT_CLIENT_SECRET: process.env.MICROSOFT_CLIENT_SECRET || 'your_microsoft_client_secret',

  // Server Port
  PORT: process.env.PORT || 3002
}; 