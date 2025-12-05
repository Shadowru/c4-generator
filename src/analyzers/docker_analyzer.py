import yaml
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging
import chardet

logger = logging.getLogger(__name__)

class DockerAnalyzer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
    def analyze(self, project_root: Path) -> Dict[str, Any]:
        """Analyze Docker configurations"""
        results = {
            "services": [],
            "networks": [],
            "volumes": [],
            "images": [],
            "dependencies": []
        }
        
        # Find Docker files
        docker_files = self._find_docker_files(project_root)
        
        for docker_file in docker_files:
            if docker_file.name.startswith("docker-compose"):
                self._analyze_docker_compose(docker_file, results)
            elif docker_file.name.startswith("Dockerfile"):
                self._analyze_dockerfile(docker_file, results)
        
        # Detect service relationships
        results["dependencies"] = self._detect_service_dependencies(results)
        
        return results
    
    def _find_docker_files(self, project_root: Path) -> List[Path]:
        """Find Docker configuration files"""
        docker_files = []
        patterns = self.config['sources']['docker']['files']
        
        for pattern in patterns:
            for path in project_root.rglob(pattern):
                if path.is_file():
                    docker_files.append(path)
        
        return docker_files
    
    def _read_file_with_encoding(self, file_path: Path) -> str:
        """Read file with automatic encoding detection"""
        try:
            # First try UTF-8
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            try:
                # Try other common encodings
                with open(file_path, 'r', encoding='latin-1') as f:
                    return f.read()
            except UnicodeDecodeError:
                # Use chardet to detect encoding
                with open(file_path, 'rb') as f:
                    raw_data = f.read()
                    result = chardet.detect(raw_data)
                    encoding = result['encoding'] if result['encoding'] else 'utf-8'
                    try:
                        return raw_data.decode(encoding)
                    except:
                        # Last resort: ignore errors
                        return raw_data.decode('utf-8', errors='ignore')
    
    def _analyze_docker_compose(self, compose_file: Path, results: Dict[str, Any]):
        """Analyze docker-compose.yml file"""
        try:
            content = self._read_file_with_encoding(compose_file)
            compose_data = yaml.safe_load(content)
            
            if not compose_data:
                return
            
            # Extract services
            services = compose_data.get('services', {})
            for service_name, service_config in services.items():
                service_info = self._extract_service_info(service_name, service_config, compose_file)
                results["services"].append(service_info)
            
            # Extract networks
            networks = compose_data.get('networks', {})
            for network_name, network_config in networks.items():
                network_info = {
                    "name": network_name,
                    "config": network_config,
                    "source_file": str(compose_file)
                }
                results["networks"].append(network_info)
            
            # Extract volumes
            volumes = compose_data.get('volumes', {})
            for volume_name, volume_config in volumes.items():
                volume_info = {
                    "name": volume_name,
                    "config": volume_config,
                    "source_file": str(compose_file)
                }
                results["volumes"].append(volume_info)
            
            logger.info(f"Analyzed docker-compose file: {compose_file}")
            
        except Exception as e:
            logger.error(f"Error analyzing docker-compose file {compose_file}: {e}")
    
    def _extract_service_info(self, service_name: str, service_config: Dict, 
                            source_file: Path) -> Dict[str, Any]:
        """Extract service information from docker-compose config"""
        service_info = {
            "name": service_name,
            "type": "docker_service",
            "source_file": str(source_file),
            "image": service_config.get('image', ''),
            "build": service_config.get('build', ''),
            "ports": service_config.get('ports', []),
            "environment": service_config.get('environment', {}),
            "depends_on": service_config.get('depends_on', []),
            "networks": service_config.get('networks', []),
            "volumes": service_config.get('volumes', []),
            "labels": service_config.get('labels', {}),
            "healthcheck": service_config.get('healthcheck', {})
        }
        
        # Detect service type from image name
        service_info["service_type"] = self._detect_service_type(
            service_info["image"],
            service_name
        )
        
        return service_info
    
    def _detect_service_type(self, image_name: str, service_name: str) -> str:
        """Detect type of service from image name"""
        if not image_name:
            return "custom"
        
        image_lower = image_name.lower()
        
        # Database services
        db_images = ["postgres", "mysql", "mongo", "redis", "elasticsearch", 
                    "cassandra", "clickhouse", "influxdb"]
        for db in db_images:
            if db in image_lower:
                return "database"
        
        # Message brokers
        broker_images = ["kafka", "rabbitmq", "nats", "activemq"]
        for broker in broker_images:
            if broker in image_lower:
                return "message_broker"
        
        # Cache
        cache_images = ["redis", "memcached"]
        for cache in cache_images:
            if cache in image_lower:
                return "cache"
        
        # Web servers
        web_images = ["nginx", "apache", "httpd", "caddy"]
        for web in web_images:
            if web in image_lower:
                return "web_server"
        
        # Application servers
        app_images = ["tomcat", "jetty", "wildfly", "jboss"]
        for app in app_images:
            if app in image_lower:
                return "app_server"
        
        # Monitoring
        monitoring_images = ["grafana", "prometheus", "jaeger", "zipkin"]
        for mon in monitoring_images:
            if mon in image_lower:
                return "monitoring"
        
        return "application"
    
    def _analyze_dockerfile(self, dockerfile: Path, results: Dict[str, Any]):
        """Analyze Dockerfile"""
        try:
            content = self._read_file_with_encoding(dockerfile)
            
            image_info = {
                "name": dockerfile.stem,
                "file_path": str(dockerfile),
                "type": "docker_image",
                "base_image": self._extract_base_image(content),
                "exposed_ports": self._extract_exposed_ports(content),
                "environment_vars": self._extract_env_vars(content),
                "volumes": self._extract_volumes(content),
                "commands": self._extract_commands(content)
            }
            
            results["images"].append(image_info)
            logger.info(f"Analyzed Dockerfile: {dockerfile}")
            
        except Exception as e:
            logger.error(f"Error analyzing Dockerfile {dockerfile}: {e}")
    
    def _extract_base_image(self, content: str) -> str:
        """Extract base image FROM directive"""
        from_pattern = r'FROM\s+([^\s\n]+)'
        match = re.search(from_pattern, content)
        return match.group(1) if match else ""
    
    def _extract_exposed_ports(self, content: str) -> List[str]:
        """Extract EXPOSE directives"""
        expose_pattern = r'EXPOSE\s+([^\n]+)'
        matches = re.findall(expose_pattern, content)
        ports = []
        for match in matches:
            ports.extend(match.split())
        return ports
    
    def _extract_env_vars(self, content: str) -> Dict[str, str]:
        """Extract ENV variables"""
        env_pattern = r'ENV\s+([^\n]+)'
        env_vars = {}
        
        matches = re.findall(env_pattern, content)
        for match in matches:
            # Parse ENV directives like "ENV KEY=VALUE" or "ENV KEY VALUE"
            parts = match.strip().split()
            if '=' in match:
                for part in parts:
                    if '=' in part:
                        key, value = part.split('=', 1)
                        env_vars[key] = value
            elif len(parts) >= 2:
                env_vars[parts[0]] = parts[1] if len(parts) > 1 else ""
        
        return env_vars
    
    def _extract_volumes(self, content: str) -> List[str]:
        """Extract VOLUME directives"""
        volume_pattern = r'VOLUME\s+([^\n]+)'
        matches = re.findall(volume_pattern, content)
        volumes = []
        for match in matches:
            # Remove quotes and split
            cleaned = match.replace('"', '').replace("'", "")
            volumes.extend(cleaned.split())
        return volumes
    
    def _extract_commands(self, content: str) -> List[Dict[str, str]]:
        """Extract RUN commands"""
        run_pattern = r'RUN\s+([^\n]+)'
        matches = re.findall(run_pattern, content)
        commands = []
        
        for match in matches:
            commands.append({
                "command": match.strip(),
                "type": "RUN"
            })
        
        return commands
    
    def _detect_service_dependencies(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect dependencies between Docker services"""
        dependencies = []
        
        for service in results["services"]:
            # Check depends_on
            for dep in service.get("depends_on", []):
                dependencies.append({
                    "source": service["name"],
                    "target": dep,
                    "type": "docker_dependency",
                    "relationship": "depends_on"
                })
            
            # Check network connections
            for network in service.get("networks", []):
                # Find other services in the same network
                for other_service in results["services"]:
                    if other_service["name"] != service["name"]:
                        if network in other_service.get("networks", []):
                            dependencies.append({
                                "source": service["name"],
                                "target": other_service["name"],
                                "type": "network_connection",
                                "relationship": "same_network"
                            })
            
            # Check volume sharing
            for volume in service.get("volumes", []):
                # Parse volume definition to find shared volumes
                if isinstance(volume, str) and ':' in volume:
                    volume_name = volume.split(':')[0]
                    # Find other services using same volume
                    for other_service in results["services"]:
                        if other_service["name"] != service["name"]:
                            for other_volume in other_service.get("volumes", []):
                                if isinstance(other_volume, str) and volume_name in other_volume:
                                    dependencies.append({
                                        "source": service["name"],
                                        "target": other_service["name"],
                                        "type": "volume_sharing",
                                        "relationship": "shared_volume"
                                    })
        
        return dependencies