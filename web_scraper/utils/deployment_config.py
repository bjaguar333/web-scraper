# -*- coding: utf-8 -*-
import json
import yaml
from typing import Dict, List, Any, Optional
from pathlib import Path

# Mock imports for testing - replace with actual imports when dependencies are installed
try:
    import docker
    from kubernetes import client, config
    HAS_DOCKER = True
    HAS_KUBERNETES = True
except ImportError:
    HAS_DOCKER = False
    HAS_KUBERNETES = False
    docker = None
    client = None
    config = None


class DeploymentConfig:
    """
    Configuration management for deploying web scrapers in different environments.
    Supports Docker, Kubernetes, and cloud deployment configurations.
    """
    
    def __init__(self, project_root: str = None):
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.config_templates = self._load_config_templates()
    
    def generate_docker_config(self, spider_config: Dict, output_dir: str = None) -> Dict:
        """Generate Docker configuration for a spider."""
        output_dir = output_dir or self.project_root / 'deploy' / 'docker'
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        docker_config = {
            'dockerfile': self._generate_dockerfile(spider_config),
            'docker_compose': self._generate_docker_compose(spider_config),
            'environment_file': self._generate_env_file(spider_config)
        }
        
        # Write configurations to files
        dockerfile_path = output_dir / 'Dockerfile'
        dockerfile_path.write_text(docker_config['dockerfile'])
        
        compose_path = output_dir / 'docker-compose.yml'
        with open(compose_path, 'w') as f:
            yaml.dump(docker_config['docker_compose'], f)
        
        env_path = output_dir / '.env'
        env_path.write_text(docker_config['environment_file'])
        
        return docker_config
    
    def _generate_dockerfile(self, spider_config: Dict) -> str:
        """Generate Dockerfile for the spider."""
        base_image = spider_config.get('deployment', {}).get('base_image', 'python:3.9-slim')
        
        dockerfile = f"""
FROM {base_image}

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    g++ \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Create non-root user
RUN useradd -m scraper
USER scraper

# Set environment variables
ENV PYTHONPATH=/app
ENV SCRAPY_SETTINGS_MODULE=web_scraper.settings

# Command to run the spider
CMD ["scrapy", "crawl", "{spider_config['name']}"]
"""
        return dockerfile.strip()
    
    def _generate_docker_compose(self, spider_config: Dict) -> Dict:
        """Generate Docker Compose configuration."""
        deployment_config = spider_config.get('deployment', {})
        
        compose_config = {
            'version': '3.8',
            'services': {
                'scraper': {
                    'build': '.',
                    'environment': self._get_docker_env_vars(spider_config),
                    'volumes': [
                        './output:/app/output:rw',
                        './logs:/app/logs:rw'
                    ],
                    'restart': 'unless-stopped',
                    'logging': {
                        'driver': 'json-file',
                        'options': {
                            'max-size': '10m',
                            'max-file': '3'
                        }
                    }
                }
            },
            'volumes': {
                'scraper_data': None
            }
        }
        
        # Add resource limits if specified
        resources = deployment_config.get('resources', {})
        if resources:
            compose_config['services']['scraper']['deploy'] = {
                'resources': {
                    'limits': {
                        'memory': resources.get('memory_limit', '512M'),
                        'cpus': str(resources.get('cpu_limit', 1.0))
                    },
                    'reservations': {
                        'memory': resources.get('memory_reservation', '256M'),
                        'cpus': str(resources.get('cpu_reservation', 0.5))
                    }
                }
            }
        
        return compose_config
    
    def _generate_env_file(self, spider_config: Dict) -> str:
        """Generate environment variables file."""
        env_vars = self._get_docker_env_vars(spider_config)
        
        env_lines = []
        for key, value in env_vars.items():
            env_lines.append(f"{key}={value}")
        
        return '\n'.join(env_lines)
    
    def _get_docker_env_vars(self, spider_config: Dict) -> Dict[str, str]:
        """Get environment variables for Docker deployment."""
        deployment_config = spider_config.get('deployment', {})
        
        env_vars = {
            'SPIDER_NAME': spider_config['name'],
            'LOG_LEVEL': deployment_config.get('log_level', 'INFO'),
            'OUTPUT_FORMAT': deployment_config.get('output_format', 'json'),
            'MAX_PAGES': str(deployment_config.get('max_pages', 1000)),
            'REQUEST_DELAY': str(deployment_config.get('request_delay', 2.0)),
        }
        
        # Add proxy settings if configured
        proxy_config = spider_config.get('anti_detection', {}).get('proxy', {})
        if proxy_config.get('enabled', False):
            env_vars.update({
                'PROXY_ENABLED': 'true',
                'PROXY_URL': proxy_config.get('url', ''),
                'PROXY_USERNAME': proxy_config.get('username', ''),
                'PROXY_PASSWORD': proxy_config.get('password', ''),
            })
        
        return env_vars
    
    def generate_kubernetes_config(self, spider_config: Dict, output_dir: str = None) -> Dict:
        """Generate Kubernetes configuration for a spider."""
        output_dir = output_dir or self.project_root / 'deploy' / 'kubernetes'
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        k8s_config = {
            'deployment': self._generate_k8s_deployment(spider_config),
            'configmap': self._generate_k8s_configmap(spider_config),
            'secret': self._generate_k8s_secret(spider_config),
            'service': self._generate_k8s_service(spider_config)
        }
        
        # Write configurations to files
        for resource_type, resource_config in k8s_config.items():
            file_path = output_dir / f'{resource_type}.yaml'
            with open(file_path, 'w') as f:
                yaml.dump(resource_config, f)
        
        return k8s_config
    
    def _generate_k8s_deployment(self, spider_config: Dict) -> Dict:
        """Generate Kubernetes Deployment configuration."""
        deployment_config = spider_config.get('deployment', {})
        resources = deployment_config.get('resources', {})
        
        deployment = {
            'apiVersion': 'apps/v1',
            'kind': 'Deployment',
            'metadata': {
                'name': f"{spider_config['name']}-scraper",
                'labels': {
                    'app': spider_config['name'],
                    'component': 'scraper'
                }
            },
            'spec': {
                'replicas': deployment_config.get('replicas', 1),
                'selector': {
                    'matchLabels': {
                        'app': spider_config['name']
                    }
                },
                'template': {
                    'metadata': {
                        'labels': {
                            'app': spider_config['name']
                        }
                    },
                    'spec': {
                        'containers': [{
                            'name': 'scraper',
                            'image': f"{spider_config['name']}-scraper:latest",
                            'envFrom': [
                                {'configMapRef': {'name': f"{spider_config['name']}-config"}},
                                {'secretRef': {'name': f"{spider_config['name']}-secrets"}}
                            ],
                            'volumeMounts': [
                                {
                                    'name': 'output-volume',
                                    'mountPath': '/app/output'
                                },
                                {
                                    'name': 'logs-volume',
                                    'mountPath': '/app/logs'
                                }
                            ],
                            'resources': {
                                'limits': {
                                    'memory': resources.get('memory_limit', '512Mi'),
                                    'cpu': str(resources.get('cpu_limit', 1.0))
                                },
                                'requests': {
                                    'memory': resources.get('memory_reservation', '256Mi'),
                                    'cpu': str(resources.get('cpu_reservation', 0.5))
                                }
                            }
                        }],
                        'volumes': [
                            {
                                'name': 'output-volume',
                                'persistentVolumeClaim': {
                                    'claimName': f"{spider_config['name']}-pvc"
                                }
                            },
                            {
                                'name': 'logs-volume',
                                'emptyDir': {}
                            }
                        ],
                        'restartPolicy': 'Always'
                    }
                }
            }
        }
        
        return deployment
    
    def _generate_k8s_configmap(self, spider_config: Dict) -> Dict:
        """Generate Kubernetes ConfigMap."""
        configmap = {
            'apiVersion': 'v1',
            'kind': 'ConfigMap',
            'metadata': {
                'name': f"{spider_config['name']}-config"
            },
            'data': {
                'SPIDER_NAME': spider_config['name'],
                'LOG_LEVEL': spider_config.get('deployment', {}).get('log_level', 'INFO'),
                'OUTPUT_FORMAT': spider_config.get('deployment', {}).get('output_format', 'json'),
            }
        }
        
        return configmap
    
    def _generate_k8s_secret(self, spider_config: Dict) -> Dict:
        """Generate Kubernetes Secret."""
        secret = {
            'apiVersion': 'v1',
            'kind': 'Secret',
            'metadata': {
                'name': f"{spider_config['name']}-secrets"
            },
            'type': 'Opaque',
            'data': {
                # These would be base64 encoded in a real implementation
                'DATABASE_URL': '',  # Placeholder
            }
        }
        
        return secret
    
    def _generate_k8s_service(self, spider_config: Dict) -> Dict:
        """Generate Kubernetes Service (if needed for monitoring)."""
        service = {
            'apiVersion': 'v1',
            'kind': 'Service',
            'metadata': {
                'name': f"{spider_config['name']}-service"
            },
            'spec': {
                'selector': {
                    'app': spider_config['name']
                },
                'ports': [
                    {
                        'port': 80,
                        'targetPort': 6800  # Scrapyd port if using
                    }
                ],
                'type': 'ClusterIP'
            }
        }
        
        return service
    
    def generate_cloud_config(self, spider_config: Dict, provider: str = 'aws', output_dir: str = None) -> Dict:
        """Generate cloud-specific deployment configuration."""
        output_dir = output_dir or self.project_root / 'deploy' / 'cloud' / provider
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        cloud_configs = {
            'aws': self._generate_aws_config(spider_config),
            'gcp': self._generate_gcp_config(spider_config),
            'azure': self._generate_azure_config(spider_config)
        }
        
        config = cloud_configs.get(provider, {})
        
        # Write configuration to file
        config_path = output_dir / f'{provider}_config.json'
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        return config
    
    def _generate_aws_config(self, spider_config: Dict) -> Dict:
        """Generate AWS-specific deployment configuration."""
        return {
            'lambda_config': {
                'function_name': f"{spider_config['name']}-scraper",
                'runtime': 'python3.9',
                'handler': 'lambda_handler.handler',
                'timeout': 900,  # 15 minutes max
                'memory_size': 512,
                'environment_variables': self._get_docker_env_vars(spider_config)
            },
            'ecs_config': {
                'task_definition': {
                    'family': spider_config['name'],
                    'container_definitions': [
                        {
                            'name': 'scraper',
                            'image': f"{spider_config['name']}-scraper:latest",
                            'environment': [
                                {'name': k, 'value': v} 
                                for k, v in self._get_docker_env_vars(spider_config).items()
                            ]
                        }
                    ]
                }
            }
        }
    
    def _generate_gcp_config(self, spider_config: Dict) -> Dict:
        """Generate Google Cloud Platform configuration."""
        return {
            'cloud_function': {
                'name': spider_config['name'],
                'runtime': 'python39',
                'timeout': '540s',  # 9 minutes
                'available_memory': '512M',
                'environment_variables': self._get_docker_env_vars(spider_config)
            },
            'cloud_run': {
                'service_name': spider_config['name'],
                'container_image': f"gcr.io/project/{spider_config['name']}-scraper:latest",
                'environment_variables': self._get_docker_env_vars(spider_config)
            }
        }
    
    def _generate_azure_config(self, spider_config: Dict) -> Dict:
        """Generate Azure configuration."""
        return {
            'function_app': {
                'name': spider_config['name'],
                'runtime': 'python',
                'version': '3.9',
                'environment_variables': self._get_docker_env_vars(spider_config)
            },
            'container_instance': {
                'name': spider_config['name'],
                'image': f"acr.azurecr.io/{spider_config['name']}-scraper:latest",
                'environment_variables': self._get_docker_env_vars(spider_config)
            }
        }
    
    def create_deployment_script(self, spider_config: Dict, platform: str = 'docker', output_dir: str = None) -> str:
        """Create deployment scripts for different platforms."""
        output_dir = output_dir or self.project_root / 'deploy' / 'scripts'
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        script_templates = {
            'docker': self._generate_docker_deploy_script(spider_config),
            'kubernetes': self._generate_k8s_deploy_script(spider_config),
            'aws': self._generate_aws_deploy_script(spider_config),
            'gcp': self._generate_gcp_deploy_script(spider_config)
        }
        
        script = script_templates.get(platform, '')
        
        script_path = output_dir / f'deploy_{platform}.sh'
        script_path.write_text(script)
        script_path.chmod(0o755)  # Make executable
        
        return script
    
    def _generate_docker_deploy_script(self, spider_config: Dict) -> str:
        """Generate Docker deployment script."""
        return f"""#!/bin/bash

# Docker deployment script for {spider_config['name']}

echo "Building Docker image..."
docker build -t {spider_config['name']}-scraper .

echo "Running scraper..."
docker run -d \\
    --name {spider_config['name']}-scraper \\
    -v $(pwd)/output:/app/output \\
    -v $(pwd)/logs:/app/logs \\
    {spider_config['name']}-scraper

echo "Deployment complete!"
"""
    
    def _generate_k8s_deploy_script(self, spider_config: Dict) -> str:
        """Generate Kubernetes deployment script."""
        return f"""#!/bin/bash

# Kubernetes deployment script for {spider_config['name']}

echo "Applying Kubernetes configurations..."
kubectl apply -f kubernetes/

echo "Checking deployment status..."
kubectl get pods -l app={spider_config['name']}

echo "Deployment complete!"
"""
    
    def _generate_aws_deploy_script(self, spider_config: Dict) -> str:
        """Generate AWS deployment script."""
        return f"""#!/bin/bash

# AWS deployment script for {spider_config['name']}

echo "Building and pushing Docker image..."
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin aws_account_id.dkr.ecr.us-east-1.amazonaws.com
docker build -t {spider_config['name']}-scraper .
docker tag {spider_config['name']}-scraper:latest aws_account_id.dkr.ecr.us-east-1.amazonaws.com/{spider_config['name']}-scraper:latest
docker push aws_account_id.dkr.ecr.us-east-1.amazonaws.com/{spider_config['name']}-scraper:latest

echo "Updating ECS service..."
aws ecs update-service --cluster scraper-cluster --service {spider_config['name']}-service --force-new-deployment

echo "Deployment complete!"
"""
    
    def _generate_gcp_deploy_script(self, spider_config: Dict) -> str:
        """Generate Google Cloud deployment script."""
        return f"""#!/bin/bash

# GCP deployment script for {spider_config['name']}

echo "Building and pushing Docker image..."
gcloud auth configure-docker
docker build -t gcr.io/project/{spider_config['name']}-scraper .
docker push gcr.io/project/{spider_config['name']}-scraper

echo "Deploying to Cloud Run..."
gcloud run deploy {spider_config['name']} \\
    --image gcr.io/project/{spider_config['name']}-scraper \\
    --platform managed \\
    --region us-central1

echo "Deployment complete!"
"""
    
    def _load_config_templates(self) -> Dict:
        """Load configuration templates for different deployment platforms."""
        return {
            'docker': {
                'dockerfile_template': self._generate_dockerfile,
                'compose_template': self._generate_docker_compose
            },
            'kubernetes': {
                'deployment_template': self._generate_k8s_deployment,
                'service_template': self._generate_k8s_service
            }
        }


class MonitoringConfig:
    """Configuration for monitoring deployed scrapers."""
    
    @staticmethod
    def generate_monitoring_config(spider_config: Dict) -> Dict:
        """Generate monitoring configuration for a spider."""
        return {
            'metrics': {
                'scraped_items_total': {
                    'type': 'counter',
                    'description': 'Total number of items scraped'
                },
                'requests_total': {
                    'type': 'counter',
                    'description': 'Total number of requests made'
                },
                'errors_total': {
                    'type': 'counter',
                    'description': 'Total number of errors encountered'
                }
            },
            'alerts': {
                'high_error_rate': {
                    'condition': 'errors_total / requests_total > 0.1',
                    'severity': 'warning'
                },
                'no_scraped_items': {
                    'condition': 'scraped_items_total == 0 for 1h',
                    'severity': 'critical'
                }
            },
            'dashboards': {
                'scraper_performance': {
                    'panels': [
                        {
                            'title': 'Items Scraped',
                            'type': 'line',
                            'metric': 'scraped_items_total'
                        },
                        {
                            'title': 'Error Rate',
                            'type': 'gauge',
                            'metric': 'errors_total / requests_total'
                        }
                    ]
                }
            }
        }