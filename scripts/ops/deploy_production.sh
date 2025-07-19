#!/bin/bash
set -euo pipefail

# OrianeSearch Production Deployment Script
# Implements blue-green deployment strategy with health checks and rollback capability
# 
# Usage: ./deploy_production.sh [--env staging|production] [--image-tag TAG] [--dry-run]

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Default values
ENVIRONMENT="production"
IMAGE_TAG="latest"
DRY_RUN="false"
HEALTH_CHECK_TIMEOUT=300
HEALTH_CHECK_INTERVAL=10
ROLLBACK_ON_FAILURE="true"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        --image-tag)
            IMAGE_TAG="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN="true"
            shift
            ;;
        --no-rollback)
            ROLLBACK_ON_FAILURE="false"
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [--env staging|production] [--image-tag TAG] [--dry-run] [--no-rollback]"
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
NC='\033[0m' # No Color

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
        "DOCKER_REGISTRY"
        "KUBERNETES_NAMESPACE"
        "DATABASE_URL"
        "REDIS_URL"
        "AWS_S3_BUCKET_NAME"
        "QDRANT_URL"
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
    log_info "Checking deployment prerequisites..."
    
    # Check kubectl
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed or not in PATH"
        exit 1
    fi
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    # Check Kubernetes cluster connectivity
    if ! kubectl cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster"
        exit 1
    fi
    
    # Check namespace exists
    if ! kubectl get namespace "$KUBERNETES_NAMESPACE" &> /dev/null; then
        log_info "Creating namespace $KUBERNETES_NAMESPACE"
        if [[ "$DRY_RUN" == "false" ]]; then
            kubectl create namespace "$KUBERNETES_NAMESPACE"
        fi
    fi
    
    log_success "Prerequisites check passed"
}

# Build and push Docker image
build_and_push_image() {
    local full_image_name="${DOCKER_REGISTRY}/${PROJECT_NAME}:${IMAGE_TAG}"
    
    log_info "Building Docker image: $full_image_name"
    
    if [[ "$DRY_RUN" == "false" ]]; then
        # Build image
        docker build -t "$full_image_name" "$PROJECT_ROOT"
        
        # Push to registry
        log_info "Pushing image to registry..."
        docker push "$full_image_name"
    fi
    
    log_success "Image built and pushed: $full_image_name"
    echo "$full_image_name"
}

# Get current deployment state
get_current_deployment() {
    local current_color=""
    
    if kubectl get deployment "${PROJECT_NAME}-blue" -n "$KUBERNETES_NAMESPACE" &> /dev/null; then
        current_color="blue"
    elif kubectl get deployment "${PROJECT_NAME}-green" -n "$KUBERNETES_NAMESPACE" &> /dev/null; then
        current_color="green"
    fi
    
    echo "$current_color"
}

# Determine target deployment color
get_target_color() {
    local current_color="$1"
    
    case "$current_color" in
        "blue")
            echo "green"
            ;;
        "green")
            echo "blue"
            ;;
        "")
            echo "blue"  # Default to blue for initial deployment
            ;;
    esac
}

# Deploy to target environment
deploy_to_target() {
    local image_name="$1"
    local target_color="$2"
    local deployment_name="${PROJECT_NAME}-${target_color}"
    
    log_info "Deploying to $target_color environment..."
    
    # Create Kubernetes manifests from templates
    local temp_manifest="/tmp/${deployment_name}-manifest.yaml"
    
    cat > "$temp_manifest" << EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $deployment_name
  namespace: $KUBERNETES_NAMESPACE
  labels:
    app: $PROJECT_NAME
    version: $target_color
    image-tag: $IMAGE_TAG
spec:
  replicas: 3
  selector:
    matchLabels:
      app: $PROJECT_NAME
      version: $target_color
  template:
    metadata:
      labels:
        app: $PROJECT_NAME
        version: $target_color
    spec:
      containers:
      - name: $PROJECT_NAME
        image: $image_name
        ports:
        - containerPort: 8000
        env:
        - name: ENVIRONMENT
          value: "$ENVIRONMENT"
        - name: DATABASE_URL
          value: "$DATABASE_URL"
        - name: REDIS_URL
          value: "$REDIS_URL"
        - name: AWS_S3_BUCKET_NAME
          value: "$AWS_S3_BUCKET_NAME"
        - name: QDRANT_URL
          value: "$QDRANT_URL"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: ${deployment_name}-service
  namespace: $KUBERNETES_NAMESPACE
spec:
  selector:
    app: $PROJECT_NAME
    version: $target_color
  ports:
  - port: 80
    targetPort: 8000
  type: ClusterIP
EOF
    
    if [[ "$DRY_RUN" == "false" ]]; then
        kubectl apply -f "$temp_manifest"
    else
        log_info "Would apply manifest:"
        cat "$temp_manifest"
    fi
    
    rm -f "$temp_manifest"
    log_success "Deployment manifest applied for $target_color environment"
}

# Wait for deployment to be ready
wait_for_deployment() {
    local deployment_name="$1"
    local timeout="$2"
    
    log_info "Waiting for deployment $deployment_name to be ready (timeout: ${timeout}s)..."
    
    if [[ "$DRY_RUN" == "false" ]]; then
        if kubectl rollout status deployment "$deployment_name" -n "$KUBERNETES_NAMESPACE" --timeout="${timeout}s"; then
            log_success "Deployment $deployment_name is ready"
            return 0
        else
            log_error "Deployment $deployment_name failed to become ready within ${timeout}s"
            return 1
        fi
    else
        log_info "Would wait for deployment readiness"
        return 0
    fi
}

# Perform health checks
perform_health_checks() {
    local service_name="$1"
    local timeout="$2"
    local interval="$3"
    
    log_info "Performing health checks for service $service_name..."
    
    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "Would perform health checks"
        return 0
    fi
    
    local elapsed=0
    while [[ $elapsed -lt $timeout ]]; do
        # Use kubectl port-forward to check health endpoint
        local port_forward_pid
        kubectl port-forward service/"$service_name" 8080:80 -n "$KUBERNETES_NAMESPACE" &
        port_forward_pid=$!
        
        sleep 5  # Give port-forward time to establish
        
        if curl -s -f http://localhost:8080/health > /dev/null 2>&1; then
            log_success "Health check passed for $service_name"
            kill $port_forward_pid 2>/dev/null || true
            return 0
        fi
        
        kill $port_forward_pid 2>/dev/null || true
        sleep "$interval"
        elapsed=$((elapsed + interval))
        
        log_info "Health check failed, retrying... (${elapsed}/${timeout}s elapsed)"
    done
    
    log_error "Health checks failed for $service_name after ${timeout}s"
    return 1
}

# Switch traffic to new deployment
switch_traffic() {
    local target_color="$1"
    
    log_info "Switching traffic to $target_color environment..."
    
    # Update the main service selector to point to the new deployment
    local service_manifest="/tmp/${PROJECT_NAME}-main-service.yaml"
    
    cat > "$service_manifest" << EOF
apiVersion: v1
kind: Service
metadata:
  name: ${PROJECT_NAME}-service
  namespace: $KUBERNETES_NAMESPACE
spec:
  selector:
    app: $PROJECT_NAME
    version: $target_color
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
EOF
    
    if [[ "$DRY_RUN" == "false" ]]; then
        kubectl apply -f "$service_manifest"
    else
        log_info "Would switch traffic with manifest:"
        cat "$service_manifest"
    fi
    
    rm -f "$service_manifest"
    log_success "Traffic switched to $target_color environment"
}

# Clean up old deployment
cleanup_old_deployment() {
    local old_color="$1"
    local old_deployment="${PROJECT_NAME}-${old_color}"
    local old_service="${old_deployment}-service"
    
    log_info "Cleaning up old deployment: $old_deployment"
    
    if [[ "$DRY_RUN" == "false" ]]; then
        # Delete old deployment and service
        kubectl delete deployment "$old_deployment" -n "$KUBERNETES_NAMESPACE" --ignore-not-found=true
        kubectl delete service "$old_service" -n "$KUBERNETES_NAMESPACE" --ignore-not-found=true
    else
        log_info "Would cleanup old deployment: $old_deployment"
    fi
    
    log_success "Old deployment cleaned up"
}

# Rollback to previous deployment
rollback_deployment() {
    local current_color="$1"
    local previous_color="$2"
    
    log_warning "Rolling back from $current_color to $previous_color..."
    
    # Switch traffic back to previous deployment
    switch_traffic "$previous_color"
    
    # Remove failed deployment
    cleanup_old_deployment "$current_color"
    
    log_success "Rollback completed to $previous_color environment"
}

# Main deployment function
main() {
    log_info "Starting OrianeSearch deployment to $ENVIRONMENT environment"
    log_info "Image tag: $IMAGE_TAG"
    log_info "Dry run: $DRY_RUN"
    
    # Load configuration and check prerequisites
    load_config
    check_prerequisites
    
    # Build and push Docker image
    local image_name
    image_name=$(build_and_push_image)
    
    # Determine deployment colors
    local current_color
    current_color=$(get_current_deployment)
    local target_color
    target_color=$(get_target_color "$current_color")
    
    log_info "Current active deployment: ${current_color:-none}"
    log_info "Target deployment color: $target_color"
    
    # Deploy to target environment
    deploy_to_target "$image_name" "$target_color"
    
    # Wait for deployment to be ready
    if ! wait_for_deployment "${PROJECT_NAME}-${target_color}" "$HEALTH_CHECK_TIMEOUT"; then
        if [[ "$ROLLBACK_ON_FAILURE" == "true" && -n "$current_color" ]]; then
            rollback_deployment "$target_color" "$current_color"
        fi
        exit 1
    fi
    
    # Perform health checks
    if ! perform_health_checks "${PROJECT_NAME}-${target_color}-service" "$HEALTH_CHECK_TIMEOUT" "$HEALTH_CHECK_INTERVAL"; then
        if [[ "$ROLLBACK_ON_FAILURE" == "true" && -n "$current_color" ]]; then
            rollback_deployment "$target_color" "$current_color"
        fi
        exit 1
    fi
    
    # Switch traffic to new deployment
    switch_traffic "$target_color"
    
    # Clean up old deployment after successful switch
    if [[ -n "$current_color" ]]; then
        # Wait a bit before cleanup to ensure traffic has switched
        log_info "Waiting 30 seconds before cleaning up old deployment..."
        sleep 30
        cleanup_old_deployment "$current_color"
    fi
    
    log_success "Deployment completed successfully!"
    log_success "Active deployment: $target_color"
    log_success "Image: $image_name"
}

# Handle script termination
cleanup_on_exit() {
    log_info "Deployment script interrupted or completed"
}

trap cleanup_on_exit EXIT

# Execute main function
main "$@"
