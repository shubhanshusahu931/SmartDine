# ==============================================================================
# SmartDine Frontend - Standalone High-Performance Nginx Dockerfile
# ==============================================================================
FROM nginx:1.25-alpine

# Remove default configuration
RUN rm -rf /etc/nginx/conf.d/*

# Copy custom reverse proxy & caching configuration
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf

# Copy static frontend web files
COPY frontend /usr/share/nginx/html

# Expose HTTP port
EXPOSE 80

# Healthcheck
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://localhost/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
