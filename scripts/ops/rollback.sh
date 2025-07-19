#!/bin/bash
set -euo pipefail

# OrianeSearch Rollback Script
# Provides rollback capabilities for deployments and database changes
#
# Usage: ./rollback.sh [--env staging|production] [--type deployment|database] [--backup-id ID]

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Default values
ENVIRONMENT="production"
ROLLBACK_TYPE="deployment"
BACKUP_ID=""
DRY_RUN="false"
FORCE_ROLLBACK="false"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        --type)
            ROLLBACK_TYPE="$2"
            shift 2
            ;;
        --backup-id)
            BACKUP_ID="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN="true"
            shift
            ;;
        --force)
            FORCE_ROLLBACK="true"
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [--env staging|production] [--type deployment|database] [--backup-id ID] [--dry-run] [--force]"
            echo ""
            echo "Rollback types:"
            echo "  deployment  - Rollback to previous deployment"
            echo "  database    - Rollback database to specific backup"
            echo ""
            echo "Options:"
            echo "  --backup-id  Specific backup ID to rollback to (required for database rollback)"
            echo "  --dry-run    Show what would be done without executing"
            echo "  --force      Skip confirmation prompts"
            exit 0
            ;;
        *)
            echo "Unknown option $1"
            exit 1
            ;;
    esac
done

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $*"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $*"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $*"
}

# Load environment configuration
load_config() {
    local config_file="$PROJECT_ROOT/.env.$ENVIRONMENT"
    
    if [[ -f "$config_file" ]]; then
        log_info "Loading configuration from $config_file"
        # shellcheck source=/dev/null
        source "$config_file"
    else
        log_error "Configuration file $config_file not found"
        exit 1
    fi
    
    # Validate required environment variables
    local required_vars=(
        "PROJECT_NAME"
        "KUBERNETES_NAMESPACE"
    )
    
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var:-}" ]]; then
            log_error "Required environment variable $var is not set"
            exit 1
        fi
    done
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking rollback prerequisites..."
    
    # Check kubectl for deployment rollbacks
    if [[ "$ROLLBACK_TYPE" == "deployment" ]]; then
        if ! command -v kubectl &> /dev/null; then
            log_error "kubectl is not installed or not in PATH"
            exit 1
        fi
        
        # Check Kubernetes cluster connectivity
        if ! kubectl cluster-info &> /dev/null; then
            log_error "Cannot connect to Kubernetes cluster"
            exit 1
        fi
    fi
    
    # Check database tools for database rollbacks
    if [[ "$ROLLBACK_TYPE" == "database" ]]; then
        if ! command -v pg_restore &> /dev/null && ! command -v psql &> /dev/null; then
            log_error "PostgreSQL client tools not found"
            exit 1
        fi
        
        if [[ -z "$BACKUP_ID" ]]; then
            log_error "Backup ID is required for database rollback"
            exit 1
        fi
    fi
    
    log_success "Prerequisites check passed"
}

# Get current deployment state
get_deployment_state() {
    log_info "Getting current deployment state..."
    
    local blue_deployment="${PROJECT_NAME}-blue"
    local green_deployment="${PROJECT_NAME}-green"
    local main_service="${PROJECT_NAME}-service"
    
    # Check which deployments exist
    local blue_exists=false
    local green_exists=false
    
    if kubectl get deployment "$blue_deployment" -n "$KUBERNETES_NAMESPACE" &> /dev/null; then
        blue_exists=true
    fi
    
    if kubectl get deployment "$green_deployment" -n "$KUBERNETES_NAMESPACE" &> /dev/null; then
        green_exists=true
    fi
    
    # Check which deployment is currently active (receiving traffic)
    local active_version=""
    if kubectl get service "$main_service" -n "$KUBERNETES_NAMESPACE" &> /dev/null; then
        local selector
        selector=$(kubectl get service "$main_service" -n "$KUBERNETES_NAMESPACE" -o jsonpath='{.spec.selector.version}' 2>/dev/null || echo "")
        if [[ -n "$selector" ]]; then
            active_version="$selector"
        fi
    fi
    
    log_info "Blue deployment exists: $blue_exists"
    log_info "Green deployment exists: $green_exists"
    log_info "Active deployment: ${active_version:-unknown}"
    
    # Return deployment state information
    echo "blue_exists:$blue_exists,green_exists:$green_exists,active_version:$active_version"
}

# Get deployment history
get_deployment_history() {
    local deployment_name="$1"
    
    log_info "Getting deployment history for $deployment_name..."
    
    if kubectl rollout history deployment "$deployment_name" -n "$KUBERNETES_NAMESPACE" &> /dev/null; then
        kubectl rollout history deployment "$deployment_name" -n "$KUBERNETES_NAMESPACE"
        return 0
    else
        log_warning "No deployment history found for $deployment_name"
        return 1
    fi
}

# Rollback deployment to previous version
rollback_deployment() {
    log_info "Starting deployment rollback..."
    
    local deployment_state
    deployment_state=$(get_deployment_state)
    
    # Parse deployment state
    local blue_exists green_exists active_version
    IFS=',' read -r blue_part green_part active_part <<< "$deployment_state"
    blue_exists="${blue_part#*:}"
    green_exists="${green_part#*:}"
    active_version="${active_part#*:}"
    
    if [[ "$active_version" == "unknown" ]]; then
        log_error "Cannot determine current active deployment"
        exit 1
    fi
    
    # Determine target deployment for rollback
    local target_version
    if [[ "$active_version" == "blue" ]]; then
        if [[ "$green_exists" == "true" ]]; then
            target_version="green"
        else
            log_error "Cannot rollback: green deployment does not exist"
            exit 1
        fi
    elif [[ "$active_version" == "green" ]]; then
        if [[ "$blue_exists" == "true" ]]; then
            target_version="blue"
        else
            log_error "Cannot rollback: blue deployment does not exist"
            exit 1
        fi
    else
        log_error "Invalid active deployment version: $active_version"
        exit 1
    fi
    
    log_info "Rolling back from $active_version to $target_version..."
    
    # Confirm rollback if not forced
    if [[ "$FORCE_ROLLBACK" != "true" ]]; then
        echo -n "Are you sure you want to rollback from $active_version to $target_version? (y/N): "
        read -r confirmation
        if [[ "$confirmation" != "y" && "$confirmation" != "Y" ]]; then
            log_info "Rollback cancelled by user"
            exit 0
        fi
    fi
    
    # Perform rollback by switching traffic
    if [[ "$DRY_RUN" == "false" ]]; then
        switch_traffic_to_deployment "$target_version"
        
        # Wait for traffic to switch
        log_info "Waiting for traffic to switch..."
        sleep 10
        
        # Verify rollback
        verify_deployment_rollback "$target_version"
    else
        log_info "Would rollback to $target_version deployment"
    fi
    
    log_success "Deployment rollback completed"
}

# Switch traffic to specific deployment
switch_traffic_to_deployment() {
    local target_version="$1"
    
    log_info "Switching traffic to $target_version deployment..."
    
    local service_manifest="/tmp/${PROJECT_NAME}-rollback-service.yaml"
    
    cat > "$service_manifest" << EOF
apiVersion: v1
kind: Service
metadata:
  name: ${PROJECT_NAME}-service
  namespace: $KUBERNETES_NAMESPACE
spec:
  selector:
    app: $PROJECT_NAME
    version: $target_version
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
EOF
    
    kubectl apply -f "$service_manifest"
    rm -f "$service_manifest"
    
    log_success "Traffic switched to $target_version deployment"
}

# Verify deployment rollback
verify_deployment_rollback() {
    local expected_version="$1"
    local max_attempts=30
    local attempt=1
    
    log_info "Verifying deployment rollback to $expected_version..."
    
    while [[ $attempt -le $max_attempts ]]; do
        # Check service selector
        local current_selector
        current_selector=$(kubectl get service "${PROJECT_NAME}-service" -n "$KUBERNETES_NAMESPACE" -o jsonpath='{.spec.selector.version}' 2>/dev/null || echo "")
        
        if [[ "$current_selector" == "$expected_version" ]]; then
            # Perform health check
            log_info "Performing health check on rolled back deployment..."
            
            # Use port-forward to check health
            kubectl port-forward service/"${PROJECT_NAME}-service" 8080:80 -n "$KUBERNETES_NAMESPACE" &
            local port_forward_pid=$!
            
            sleep 5  # Give port-forward time to establish
            
            if curl -s -f http://localhost:8080/health > /dev/null 2>&1; then
                log_success "Health check passed - rollback verified"
                kill $port_forward_pid 2>/dev/null || true
                return 0
            else
                kill $port_forward_pid 2>/dev/null || true
                log_warning "Health check failed on attempt $attempt"
            fi
        else
            log_info "Service selector not yet updated (attempt $attempt/$max_attempts)"
        fi
        
        sleep 5
        ((attempt++))
    done
    
    log_error "Failed to verify deployment rollback after $max_attempts attempts"
    return 1
}

# List available database backups
list_database_backups() {
    local backup_root="/backups/orianesearch/$ENVIRONMENT"
    
    log_info "Available database backups for $ENVIRONMENT environment:"
    
    if [[ -d "$backup_root" ]]; then
        find "$backup_root" -name "manifest.json" | while read -r manifest; do
            local backup_dir
            backup_dir=$(dirname "$manifest")
            local backup_id
            backup_id=$(basename "$backup_dir")
            
            local backup_date
            backup_date=$(grep '"created_at"' "$manifest" | cut -d'"' -f4 || echo "unknown")
            
            local backup_size
            backup_size=$(grep '"backup_size"' "$manifest" | cut -d'"' -f4 || echo "unknown")
            
            echo "  Backup ID: $backup_id"
            echo "    Date: $backup_date"
            echo "    Size: $backup_size"
            echo "    Location: $backup_dir"
            echo ""
        done
    else
        log_warning "No backup directory found at $backup_root"
    fi
}

# Rollback database to specific backup
rollback_database() {
    log_info "Starting database rollback to backup: $BACKUP_ID"
    
    local backup_root="/backups/orianesearch/$ENVIRONMENT"
    local backup_dir="$backup_root/$BACKUP_ID"
    local pg_backup_dir="$backup_dir/postgresql"
    
    # Verify backup exists
    if [[ ! -d "$backup_dir" ]]; then
        log_error "Backup directory not found: $backup_dir"
        log_info "Available backups:"
        list_database_backups
        exit 1
    fi
    
    # Verify backup manifest
    local manifest_file="$backup_dir/manifest.json"
    if [[ ! -f "$manifest_file" ]]; then
        log_error "Backup manifest not found: $manifest_file"
        exit 1
    fi
    
    # Find database backup files
    local sql_backup_file=""
    local custom_backup_file=""
    
    if [[ -f "$pg_backup_dir/database_${BACKUP_ID}.sql.gz" ]]; then
        sql_backup_file="$pg_backup_dir/database_${BACKUP_ID}.sql.gz"
    elif [[ -f "$pg_backup_dir/database_${BACKUP_ID}.sql" ]]; then
        sql_backup_file="$pg_backup_dir/database_${BACKUP_ID}.sql"
    fi
    
    if [[ -f "$pg_backup_dir/database_${BACKUP_ID}.custom" ]]; then
        custom_backup_file="$pg_backup_dir/database_${BACKUP_ID}.custom"
    fi
    
    if [[ -z "$sql_backup_file" && -z "$custom_backup_file" ]]; then
        log_error "No database backup files found in $pg_backup_dir"
        exit 1
    fi
    
    # Show backup information
    log_info "Backup information:"
    log_info "  Backup ID: $BACKUP_ID"
    log_info "  Backup directory: $backup_dir"
    if [[ -n "$sql_backup_file" ]]; then
        log_info "  SQL backup: $sql_backup_file"
    fi
    if [[ -n "$custom_backup_file" ]]; then
        log_info "  Custom backup: $custom_backup_file"
    fi
    
    # Confirm rollback
    if [[ "$FORCE_ROLLBACK" != "true" ]]; then
        echo -n "Are you sure you want to rollback the database to backup $BACKUP_ID? This will OVERWRITE current data! (y/N): "
        read -r confirmation
        if [[ "$confirmation" != "y" && "$confirmation" != "Y" ]]; then
            log_info "Database rollback cancelled by user"
            exit 0
        fi
    fi
    
    # Perform database rollback
    if [[ "$DRY_RUN" == "false" ]]; then
        perform_database_restore "$sql_backup_file" "$custom_backup_file"
    else
        log_info "Would restore database from backup $BACKUP_ID"
    fi
    
    log_success "Database rollback completed"
}

# Perform database restore
perform_database_restore() {
    local sql_backup_file="$1"
    local custom_backup_file="$2"
    
    log_info "Starting database restore..."
    
    # Extract connection parameters from DATABASE_URL
    local db_host db_port db_name db_user db_password
    
    if [[ "$DATABASE_URL" =~ postgresql://([^:]+):([^@]+)@([^:]+):([0-9]+)/(.+) ]]; then
        db_user="${BASH_REMATCH[1]}"
        db_password="${BASH_REMATCH[2]}"
        db_host="${BASH_REMATCH[3]}"
        db_port="${BASH_REMATCH[4]}"
        db_name="${BASH_REMATCH[5]}"
    else
        log_error "Invalid DATABASE_URL format"
        exit 1
    fi
    
    # Set PGPASSWORD to avoid password prompts
    export PGPASSWORD="$db_password"
    
    # Create a temporary backup of current database
    log_info "Creating temporary backup of current database..."
    local temp_backup="/tmp/pre_rollback_backup_$(date +%s).sql"
    pg_dump -h "$db_host" -p "$db_port" -U "$db_user" -d "$db_name" \
            --no-owner --no-acl --file="$temp_backup" || {
        log_error "Failed to create temporary backup"
        unset PGPASSWORD
        exit 1
    }
    log_success "Temporary backup created: $temp_backup"
    
    # Terminate active connections (except our own)
    log_info "Terminating active database connections..."
    psql -h "$db_host" -p "$db_port" -U "$db_user" -d "postgres" -c "
        SELECT pg_terminate_backend(pid)
        FROM pg_stat_activity
        WHERE datname = '$db_name' AND pid <> pg_backend_pid();" || true
    
    # Drop and recreate database
    log_info "Dropping and recreating database..."
    psql -h "$db_host" -p "$db_port" -U "$db_user" -d "postgres" << EOF || {
        log_error "Failed to recreate database"
        unset PGPASSWORD
        exit 1
    }
DROP DATABASE IF EXISTS "$db_name";
CREATE DATABASE "$db_name";
EOF
    
    # Restore from backup
    if [[ -n "$custom_backup_file" ]]; then
        log_info "Restoring from custom format backup..."
        pg_restore -h "$db_host" -p "$db_port" -U "$db_user" -d "$db_name" \
                   --no-owner --no-acl --verbose "$custom_backup_file" || {
            log_error "Failed to restore from custom backup"
            log_info "Attempting to restore temporary backup..."
            psql -h "$db_host" -p "$db_port" -U "$db_user" -d "$db_name" -f "$temp_backup" || true
            unset PGPASSWORD
            exit 1
        }
    elif [[ -n "$sql_backup_file" ]]; then
        log_info "Restoring from SQL backup..."
        
        if [[ "$sql_backup_file" == *.gz ]]; then
            # Decompress and restore
            gunzip -c "$sql_backup_file" | psql -h "$db_host" -p "$db_port" -U "$db_user" -d "$db_name" || {
                log_error "Failed to restore from compressed SQL backup"
                log_info "Attempting to restore temporary backup..."
                psql -h "$db_host" -p "$db_port" -U "$db_user" -d "$db_name" -f "$temp_backup" || true
                unset PGPASSWORD
                exit 1
            }
        else
            # Restore directly
            psql -h "$db_host" -p "$db_port" -U "$db_user" -d "$db_name" -f "$sql_backup_file" || {
                log_error "Failed to restore from SQL backup"
                log_info "Attempting to restore temporary backup..."
                psql -h "$db_host" -p "$db_port" -U "$db_user" -d "$db_name" -f "$temp_backup" || true
                unset PGPASSWORD
                exit 1
            }
        fi
    fi
    
    # Clean up environment
    unset PGPASSWORD
    
    # Clean up temporary backup after successful restore
    rm -f "$temp_backup"
    
    log_success "Database restore completed successfully"
}

# Main rollback function
main() {
    log_info "Starting OrianeSearch rollback process"
    log_info "Environment: $ENVIRONMENT"
    log_info "Rollback type: $ROLLBACK_TYPE"
    log_info "Dry run: $DRY_RUN"
    
    # Load configuration and check prerequisites
    load_config
    check_prerequisites
    
    case "$ROLLBACK_TYPE" in
        "deployment")
            rollback_deployment
            ;;
        "database")
            if [[ -z "$BACKUP_ID" ]]; then
                log_info "No backup ID specified, showing available backups:"
                list_database_backups
                exit 1
            fi
            rollback_database
            ;;
        *)
            log_error "Invalid rollback type: $ROLLBACK_TYPE"
            log_error "Valid types: deployment, database"
            exit 1
            ;;
    esac
    
    log_success "Rollback process completed successfully"
}

# Handle script termination
cleanup_on_exit() {
    log_info "Rollback script interrupted or completed"
}

trap cleanup_on_exit EXIT

# Execute main function
main "$@"
