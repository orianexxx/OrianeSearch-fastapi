#!/bin/bash
set -euo pipefail

# OrianeSearch Backup Script
# Creates backups of database, vector database, and file storage
#
# Usage: ./backup.sh [--env staging|production] [--type full|incremental] [--retention-days N]

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Default values
ENVIRONMENT="production"
BACKUP_TYPE="full"
RETENTION_DAYS=7
BACKUP_ROOT="/backups/orianesearch"
TIMESTAMP=$(date '+%Y%m%d_%H%M%S')

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        --type)
            BACKUP_TYPE="$2"
            shift 2
            ;;
        --retention-days)
            RETENTION_DAYS="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [--env staging|production] [--type full|incremental] [--retention-days N]"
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
    
    # Set backup paths
    BACKUP_DIR="$BACKUP_ROOT/$ENVIRONMENT/$TIMESTAMP"
    PG_BACKUP_DIR="$BACKUP_DIR/postgresql"
    QDRANT_BACKUP_DIR="$BACKUP_DIR/qdrant"
    S3_BACKUP_DIR="$BACKUP_DIR/s3"
    REDIS_BACKUP_DIR="$BACKUP_DIR/redis"
}

# Create backup directories
create_backup_dirs() {
    log_info "Creating backup directories..."
    
    mkdir -p "$PG_BACKUP_DIR"
    mkdir -p "$QDRANT_BACKUP_DIR"
    mkdir -p "$S3_BACKUP_DIR"
    mkdir -p "$REDIS_BACKUP_DIR"
    
    log_success "Backup directories created at $BACKUP_DIR"
}

# Backup PostgreSQL database
backup_postgresql() {
    log_info "Starting PostgreSQL backup..."
    
    local pg_dump_file="$PG_BACKUP_DIR/database_${TIMESTAMP}.sql"
    local pg_custom_file="$PG_BACKUP_DIR/database_${TIMESTAMP}.custom"
    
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
        return 1
    fi
    
    # Set PGPASSWORD to avoid password prompts
    export PGPASSWORD="$db_password"
    
    # Create SQL dump
    log_info "Creating SQL dump..."
    if pg_dump -h "$db_host" -p "$db_port" -U "$db_user" -d "$db_name" \
               --verbose --no-owner --no-acl \
               --file="$pg_dump_file"; then
        log_success "SQL dump created: $pg_dump_file"
    else
        log_error "Failed to create SQL dump"
        return 1
    fi
    
    # Create custom format dump (for faster restore)
    log_info "Creating custom format dump..."
    if pg_dump -h "$db_host" -p "$db_port" -U "$db_user" -d "$db_name" \
               --verbose --no-owner --no-acl --format=custom \
               --file="$pg_custom_file"; then
        log_success "Custom format dump created: $pg_custom_file"
    else
        log_warning "Failed to create custom format dump, but SQL dump succeeded"
    fi
    
    # Compress SQL dump
    log_info "Compressing SQL dump..."
    if gzip "$pg_dump_file"; then
        log_success "SQL dump compressed: ${pg_dump_file}.gz"
    else
        log_warning "Failed to compress SQL dump"
    fi
    
    # Clean up environment
    unset PGPASSWORD
    
    log_success "PostgreSQL backup completed"
}

# Backup Qdrant vector database
backup_qdrant() {
    log_info "Starting Qdrant backup..."
    
    local qdrant_backup_file="$QDRANT_BACKUP_DIR/qdrant_${TIMESTAMP}.tar.gz"
    
    # Check if Qdrant is running in Kubernetes
    if kubectl get pods -l app=qdrant -n "${KUBERNETES_NAMESPACE:-default}" &> /dev/null; then
        log_info "Backing up Qdrant from Kubernetes..."
        
        # Get the Qdrant pod name
        local qdrant_pod
        qdrant_pod=$(kubectl get pods -l app=qdrant -n "${KUBERNETES_NAMESPACE:-default}" -o jsonpath='{.items[0].metadata.name}')
        
        if [[ -n "$qdrant_pod" ]]; then
            # Create snapshot via API
            kubectl exec "$qdrant_pod" -n "${KUBERNETES_NAMESPACE:-default}" -- \
                curl -X POST "http://localhost:6333/collections/user_images/snapshots" || true
            kubectl exec "$qdrant_pod" -n "${KUBERNETES_NAMESPACE:-default}" -- \
                curl -X POST "http://localhost:6333/collections/user_videos/snapshots" || true
            kubectl exec "$qdrant_pod" -n "${KUBERNETES_NAMESPACE:-default}" -- \
                curl -X POST "http://localhost:6333/collections/watched_frames/snapshots" || true
            
            # Copy snapshots from pod
            kubectl cp "${KUBERNETES_NAMESPACE:-default}/$qdrant_pod:/qdrant/snapshots" "$QDRANT_BACKUP_DIR/" || true
        fi
        
    elif [[ -n "${QDRANT_URL:-}" ]]; then
        log_info "Creating Qdrant snapshots via API..."
        
        # Create snapshots for each collection
        local collections=("user_images" "user_videos" "watched_frames")
        
        for collection in "${collections[@]}"; do
            log_info "Creating snapshot for collection: $collection"
            
            # Create snapshot
            local snapshot_response
            snapshot_response=$(curl -s -X POST "$QDRANT_URL/collections/$collection/snapshots" || echo "")
            
            if [[ -n "$snapshot_response" ]]; then
                local snapshot_name
                snapshot_name=$(echo "$snapshot_response" | grep -o '"name":"[^"]*"' | cut -d'"' -f4 || echo "")
                
                if [[ -n "$snapshot_name" ]]; then
                    log_info "Downloading snapshot: $snapshot_name"
                    curl -s -o "$QDRANT_BACKUP_DIR/${collection}_${snapshot_name}" \
                         "$QDRANT_URL/collections/$collection/snapshots/$snapshot_name" || true
                fi
            fi
        done
        
    else
        log_warning "No Qdrant connection available for backup"
        return 0
    fi
    
    # Create archive of all Qdrant backups
    if [[ -d "$QDRANT_BACKUP_DIR" && -n "$(ls -A "$QDRANT_BACKUP_DIR" 2>/dev/null)" ]]; then
        log_info "Creating Qdrant backup archive..."
        tar -czf "$qdrant_backup_file" -C "$QDRANT_BACKUP_DIR" . || true
        
        if [[ -f "$qdrant_backup_file" ]]; then
            log_success "Qdrant backup archive created: $qdrant_backup_file"
            # Clean up individual files
            find "$QDRANT_BACKUP_DIR" -type f ! -name "*.tar.gz" -delete
        fi
    fi
    
    log_success "Qdrant backup completed"
}

# Backup S3 bucket contents
backup_s3() {
    log_info "Starting S3 backup..."
    
    if [[ -z "${AWS_S3_BUCKET_NAME:-}" ]]; then
        log_warning "No S3 bucket configured, skipping S3 backup"
        return 0
    fi
    
    # Check if AWS CLI is available
    if ! command -v aws &> /dev/null; then
        log_warning "AWS CLI not found, skipping S3 backup"
        return 0
    fi
    
    local s3_manifest="$S3_BACKUP_DIR/s3_manifest_${TIMESTAMP}.txt"
    local s3_sync_log="$S3_BACKUP_DIR/s3_sync_${TIMESTAMP}.log"
    
    # Create manifest of all files in S3 bucket
    log_info "Creating S3 manifest..."
    if aws s3 ls "s3://$AWS_S3_BUCKET_NAME" --recursive > "$s3_manifest"; then
        log_success "S3 manifest created: $s3_manifest"
    else
        log_error "Failed to create S3 manifest"
        return 1
    fi
    
    # For full backup, sync entire bucket
    if [[ "$BACKUP_TYPE" == "full" ]]; then
        log_info "Performing full S3 sync..."
        
        if aws s3 sync "s3://$AWS_S3_BUCKET_NAME" "$S3_BACKUP_DIR/data" \
                  --exclude "*.tmp" --exclude "*/temp/*" \
                  2>&1 | tee "$s3_sync_log"; then
            log_success "Full S3 sync completed"
        else
            log_error "S3 sync failed"
            return 1
        fi
        
    else
        # For incremental backup, sync only recent files
        local since_date
        since_date=$(date -d "$RETENTION_DAYS days ago" '+%Y-%m-%d')
        
        log_info "Performing incremental S3 sync since $since_date..."
        
        # This is a simplified approach - in practice, you might want to use
        # more sophisticated filtering based on object metadata
        if aws s3 sync "s3://$AWS_S3_BUCKET_NAME" "$S3_BACKUP_DIR/data" \
                  --exclude "*" --include "*$(date +%Y)*" \
                  2>&1 | tee "$s3_sync_log"; then
            log_success "Incremental S3 sync completed"
        else
            log_warning "S3 incremental sync had issues, check log: $s3_sync_log"
        fi
    fi
    
    # Compress backup if significant size
    local backup_size
    backup_size=$(du -sh "$S3_BACKUP_DIR/data" 2>/dev/null | cut -f1 || echo "0")
    
    log_info "S3 backup size: $backup_size"
    log_success "S3 backup completed"
}

# Backup Redis cache (optional)
backup_redis() {
    log_info "Starting Redis backup..."
    
    if [[ -z "${REDIS_URL:-}" ]]; then
        log_warning "No Redis URL configured, skipping Redis backup"
        return 0
    fi
    
    # Check if Redis CLI is available
    if ! command -v redis-cli &> /dev/null; then
        log_warning "redis-cli not found, skipping Redis backup"
        return 0
    fi
    
    local redis_dump="$REDIS_BACKUP_DIR/redis_${TIMESTAMP}.rdb"
    
    # Parse Redis URL
    local redis_host redis_port redis_password
    
    if [[ "$REDIS_URL" =~ redis://([^:]+):([0-9]+) ]]; then
        redis_host="${BASH_REMATCH[1]}"
        redis_port="${BASH_REMATCH[2]}"
    elif [[ "$REDIS_URL" =~ redis://:([^@]+)@([^:]+):([0-9]+) ]]; then
        redis_password="${BASH_REMATCH[1]}"
        redis_host="${BASH_REMATCH[2]}"
        redis_port="${BASH_REMATCH[3]}"
    else
        log_warning "Unable to parse Redis URL, using defaults"
        redis_host="localhost"
        redis_port="6379"
    fi
    
    # Create Redis backup
    log_info "Creating Redis backup..."
    
    local redis_cli_args=("-h" "$redis_host" "-p" "$redis_port")
    if [[ -n "${redis_password:-}" ]]; then
        redis_cli_args+=("-a" "$redis_password")
    fi
    
    # Trigger BGSAVE and wait for completion
    if redis-cli "${redis_cli_args[@]}" BGSAVE; then
        # Wait for background save to complete
        while redis-cli "${redis_cli_args[@]}" LASTSAVE | read -r last_save; do
            sleep 1
            local current_save
            current_save=$(redis-cli "${redis_cli_args[@]}" LASTSAVE)
            if [[ "$current_save" != "$last_save" ]]; then
                break
            fi
        done
        
        log_success "Redis backup triggered successfully"
    else
        log_warning "Failed to trigger Redis backup"
        return 0
    fi
    
    log_success "Redis backup completed"
}

# Create backup manifest
create_backup_manifest() {
    log_info "Creating backup manifest..."
    
    local manifest_file="$BACKUP_DIR/manifest.json"
    
    cat > "$manifest_file" << EOF
{
    "backup_id": "$TIMESTAMP",
    "environment": "$ENVIRONMENT",
    "backup_type": "$BACKUP_TYPE",
    "created_at": "$(date -u '+%Y-%m-%dT%H:%M:%S.%3NZ')",
    "retention_days": $RETENTION_DAYS,
    "components": {
        "postgresql": {
            "enabled": true,
            "path": "postgresql/"
        },
        "qdrant": {
            "enabled": true,
            "path": "qdrant/"
        },
        "s3": {
            "enabled": $([ -n "${AWS_S3_BUCKET_NAME:-}" ] && echo "true" || echo "false"),
            "path": "s3/"
        },
        "redis": {
            "enabled": $([ -n "${REDIS_URL:-}" ] && echo "true" || echo "false"),
            "path": "redis/"
        }
    },
    "backup_size": "$(du -sh "$BACKUP_DIR" 2>/dev/null | cut -f1 || echo 'unknown')",
    "files": [
$(find "$BACKUP_DIR" -type f -exec basename {} \; | sed 's/^/        "/; s/$/",/' | sed '$ s/,$//')
    ]
}
EOF
    
    log_success "Backup manifest created: $manifest_file"
}

# Clean up old backups
cleanup_old_backups() {
    log_info "Cleaning up backups older than $RETENTION_DAYS days..."
    
    local env_backup_dir="$BACKUP_ROOT/$ENVIRONMENT"
    
    if [[ -d "$env_backup_dir" ]]; then
        # Find and remove old backup directories
        local deleted_count=0
        
        find "$env_backup_dir" -maxdepth 1 -type d -mtime +$RETENTION_DAYS -name "*_*" | while read -r old_backup; do
            log_info "Removing old backup: $(basename "$old_backup")"
            rm -rf "$old_backup"
            ((deleted_count++)) || true
        done
        
        log_success "Cleanup completed, removed old backups"
    else
        log_info "No backup directory found for cleanup"
    fi
}

# Verify backup integrity
verify_backup() {
    log_info "Verifying backup integrity..."
    
    local verification_failed=false
    
    # Check PostgreSQL backup
    if [[ -f "$PG_BACKUP_DIR/database_${TIMESTAMP}.sql.gz" ]]; then
        if gzip -t "$PG_BACKUP_DIR/database_${TIMESTAMP}.sql.gz"; then
            log_success "PostgreSQL backup integrity check passed"
        else
            log_error "PostgreSQL backup integrity check failed"
            verification_failed=true
        fi
    fi
    
    # Check Qdrant backup
    if [[ -f "$QDRANT_BACKUP_DIR/qdrant_${TIMESTAMP}.tar.gz" ]]; then
        if tar -tzf "$QDRANT_BACKUP_DIR/qdrant_${TIMESTAMP}.tar.gz" >/dev/null; then
            log_success "Qdrant backup integrity check passed"
        else
            log_error "Qdrant backup integrity check failed"
            verification_failed=true
        fi
    fi
    
    # Check backup directory size
    local backup_size_bytes
    backup_size_bytes=$(du -sb "$BACKUP_DIR" 2>/dev/null | cut -f1 || echo "0")
    
    if [[ "$backup_size_bytes" -gt 1000 ]]; then  # At least 1KB
        log_success "Backup size check passed: $(du -sh "$BACKUP_DIR" | cut -f1)"
    else
        log_error "Backup size check failed: backup too small"
        verification_failed=true
    fi
    
    if [[ "$verification_failed" == "true" ]]; then
        log_error "Backup verification failed!"
        return 1
    else
        log_success "Backup verification passed"
        return 0
    fi
}

# Main backup function
main() {
    log_info "Starting OrianeSearch backup process"
    log_info "Environment: $ENVIRONMENT"
    log_info "Backup type: $BACKUP_TYPE"
    log_info "Retention: $RETENTION_DAYS days"
    
    # Load configuration
    load_config
    
    # Create backup directories
    create_backup_dirs
    
    # Perform backups
    backup_postgresql
    backup_qdrant
    backup_s3
    backup_redis
    
    # Create backup manifest
    create_backup_manifest
    
    # Verify backup integrity
    if verify_backup; then
        log_success "All backups completed successfully!"
        log_success "Backup location: $BACKUP_DIR"
        log_success "Backup size: $(du -sh "$BACKUP_DIR" | cut -f1)"
    else
        log_error "Backup verification failed!"
        exit 1
    fi
    
    # Clean up old backups
    cleanup_old_backups
    
    log_success "Backup process completed"
}

# Handle script termination
cleanup_on_exit() {
    log_info "Backup script interrupted or completed"
}

trap cleanup_on_exit EXIT

# Execute main function
main "$@"
