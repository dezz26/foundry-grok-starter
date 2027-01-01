using 'main.bicep'

param appName = 'grokapp'
param modelCapacity = 10

// Set these through scripts/deploy.sh, or uncomment them here.
param containerImage = readEnvironmentVariable('CONTAINER_IMAGE', '')
param entraClientId = readEnvironmentVariable('ENTRA_CLIENT_ID', '')
