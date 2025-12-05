from typing import Dict, List, Any, Set, Tuple
import re
import logging

logger = logging.getLogger(__name__)

class RelationshipDetector:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
    def detect(self, code_data: Dict[str, Any], docker_data: Dict[str, Any],
               terraform_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect relationships between all components"""
        relationships = []
        
        # Detect code-level relationships
        code_relationships = self._detect_code_relationships(code_data)
        relationships.extend(code_relationships)
        
        # Detect Docker service relationships
        docker_relationships = self._detect_docker_relationships(docker_data)
        relationships.extend(docker_relationships)
        
        # Detect Terraform resource relationships
        terraform_relationships = self._detect_terraform_relationships(terraform_data)
        relationships.extend(terraform_relationships)
        
        # Cross-reference between different sources
        cross_relationships = self._detect_cross_source_relationships(
            code_data, docker_data, terraform_data
        )
        relationships.extend(cross_relationships)
        
        # Deduplicate relationships
        relationships = self._deduplicate_relationships(relationships)
        
        logger.info(f"Detected {len(relationships)} relationships")
        return relationships
    
    def _detect_code_relationships(self, code_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect relationships within code"""
        relationships = []
        
        # Map service names to their endpoints
        service_endpoints = {}
        for service in code_data.get("services", []):
            service_name = service.get("name", "")
            if service_name:
                service_endpoints[service_name] = service.get("endpoints", [])
        
        # Analyze endpoints for inter-service communication
        for endpoint in code_data.get("endpoints", []):
            endpoint_path = endpoint.get("path", "")
            if endpoint_path:
                # Look for references to other services in endpoint paths
                target_service = self._find_target_service(endpoint_path, service_endpoints)
                if target_service:
                    relationships.append({
                        "source": endpoint.get("service", "unknown"),
                        "target": target_service,
                        "type": "http_call",
                        "protocol": "REST",
                        "description": f"HTTP {endpoint.get('method', 'GET')} {endpoint_path}",
                        "source_type": "code",
                        "target_type": "code"
                    })
        
        # Analyze dependencies between code components
        for dependency in code_data.get("dependencies", []):
            # Check if dependency is internal or external
            dep_module = dependency.get("module", "")
            if self._is_internal_dependency(dep_module, code_data):
                relationships.append({
                    "source": dependency.get("source", "unknown"),
                    "target": self._extract_service_from_module(dep_module),
                    "type": "code_dependency",
                    "description": f"Imports {dep_module}",
                    "source_type": "code",
                    "target_type": "code"
                })
            else:
                relationships.append({
                    "source": dependency.get("source", "unknown"),
                    "target": dep_module,
                    "type": "external_dependency",
                    "description": f"External library: {dep_module}",
                    "source_type": "code",
                    "target_type": "external"
                })
        
        return relationships
    
    def _find_target_service(self, endpoint_path: str, service_endpoints: Dict[str, List]) -> str:
        """Find target service from endpoint path"""
        # Simple heuristic: look for service name in path
        path_lower = endpoint_path.lower()
        
        for service_name, endpoints in service_endpoints.items():
            service_name_lower = service_name.lower()
            
            # Check if service name appears in path
            if service_name_lower in path_lower and service_name_lower != "":
                return service_name
            
            # Check endpoints of this service
            for ep in endpoints:
                ep_path = ep.get("path", "").lower()
                if ep_path and ep_path in path_lower:
                    return service_name
        
        return ""
    
    def _is_internal_dependency(self, module: str, code_data: Dict[str, Any]) -> bool:
        """Check if dependency is internal to the project"""
        if not module:
            return False
        
        # Check if module corresponds to a known service
        for service in code_data.get("services", []):
            service_name = service.get("name", "").lower()
            if service_name and service_name in module.lower():
                return True
        
        return False
    
    def _extract_service_from_module(self, module: str) -> str:
        """Extract service name from module path"""
        parts = module.split('.')
        if len(parts) > 1:
            # Take the last meaningful part
            for part in reversed(parts):
                if part and part not in ['com', 'org', 'example', 'app']:
                    return part
        return module
    
    def _detect_docker_relationships(self, docker_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect relationships within Docker configuration"""
        relationships = []
        
        # Add relationships from Docker analyzer
        relationships.extend(docker_data.get("dependencies", []))
        
        # Detect network-based relationships
        network_map = {}
        for service in docker_data.get("services", []):
            for network in service.get("networks", []):
                if network not in network_map:
                    network_map[network] = []
                network_map[network].append(service["name"])
        
        # Create relationships for services sharing networks
        for network, services in network_map.items():
            if len(services) > 1:
                for i in range(len(services)):
                    for j in range(i + 1, len(services)):
                        relationships.append({
                            "source": services[i],
                            "target": services[j],
                            "type": "network_connection",
                            "relationship": "same_network",
                            "network": network,
                            "source_type": "docker",
                            "target_type": "docker"
                        })
        
        return relationships
    
    def _detect_terraform_relationships(self, terraform_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect relationships within Terraform configuration"""
        relationships = []
        
        # Add relationships from Terraform analyzer
        relationships.extend(terraform_data.get("dependencies", []))
        
        # Detect infrastructure component relationships
        resources_by_category = {}
        for resource in terraform_data.get("resources", []):
            category = resource.get("category", "other")
            if category not in resources_by_category:
                resources_by_category[category] = []
            resources_by_category[category].append(resource)
        
        # Create logical relationships based on categories
        category_dependencies = {
            "compute": ["networking", "security"],
            "database": ["networking", "security"],
            "kubernetes": ["compute", "networking"]
        }
        
        for source_category, target_categories in category_dependencies.items():
            if source_category in resources_by_category:
                for target_category in target_categories:
                    if target_category in resources_by_category:
                        # Create relationships between resources of these categories
                        for source_resource in resources_by_category[source_category]:
                            for target_resource in resources_by_category[target_category]:
                                relationships.append({
                                    "source": source_resource["id"],
                                    "target": target_resource["id"],
                                    "type": "infrastructure_dependency",
                                    "description": f"{source_category} depends on {target_category}",
                                    "source_type": "terraform",
                                    "target_type": "terraform"
                                })
        
        return relationships
    
    def _detect_cross_source_relationships(self, code_data: Dict[str, Any],
                                          docker_data: Dict[str, Any],
                                          terraform_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect relationships between different sources"""
        relationships = []
        
        # Map Docker services to code services
        docker_service_map = {}
        for service in docker_data.get("services", []):
            service_name = service["name"]
            image = service.get("image", "")
            
            # Try to match with code services
            code_service = self._find_matching_code_service(service_name, image, code_data)
            if code_service:
                docker_service_map[service_name] = code_service
                relationships.append({
                    "source": service_name,
                    "target": code_service,
                    "type": "deployment",
                    "description": f"Docker service runs code service",
                    "source_type": "docker",
                    "target_type": "code"
                })
        
        # Map Terraform resources to Docker services
        for resource in terraform_data.get("resources", []):
            resource_id = resource["id"]
            resource_type = resource["type"]
            
            # Check if this resource hosts any Docker service
            if resource_type in ["aws_ecs_service", "aws_ecs_task_definition",
                                "google_cloud_run_service", "azurerm_container_group"]:
                # Try to match with Docker services
                for docker_service in docker_data.get("services", []):
                    service_name = docker_service["name"]
                    if service_name.lower() in resource_id.lower():
                        relationships.append({
                            "source": resource_id,
                            "target": service_name,
                            "type": "hosting",
                            "description": f"Terraform resource hosts Docker service",
                            "source_type": "terraform",
                            "target_type": "docker"
                        })
            
            # Check for database resources that might be used by code
            elif resource.get("category") == "database":
                # Look for database connections in code
                for service in code_data.get("services", []):
                    # Check service dependencies for database libraries
                    deps = service.get("dependencies", [])
                    for dep in deps:
                        if any(db_lib in str(dep).lower() for db_lib in 
                              ["postgres", "mysql", "mongodb", "redis"]):
                            relationships.append({
                                "source": service.get("name", "unknown"),
                                "target": resource_id,
                                "type": "database_connection",
                                "description": f"Code service connects to database",
                                "source_type": "code",
                                "target_type": "terraform"
                            })
        
        return relationships
    
    def _find_matching_code_service(self, docker_service_name: str, docker_image: str,
                                   code_data: Dict[str, Any]) -> str:
        """Find matching code service for Docker service"""
        docker_name_lower = docker_service_name.lower()
        image_lower = docker_image.lower()
        
        # Try exact name match
        for service in code_data.get("services", []):
            service_name = service.get("name", "").lower()
            if service_name and service_name in docker_name_lower:
                return service.get("name", "")
            
            # Check if service name is in image
            if service_name and service_name in image_lower:
                return service.get("name", "")
        
        # Try partial match
        for service in code_data.get("services", []):
            service_name = service.get("name", "").lower()
            if service_name:
                # Check for common prefixes/suffixes
                service_parts = service_name.split('_')
                docker_parts = docker_name_lower.split('-')
                
                # Check for common parts
                common_parts = set(service_parts) & set(docker_parts)
                if common_parts:
                    return service.get("name", "")
        
        return ""
    
    def _deduplicate_relationships(self, relationships: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate relationships"""
        seen = set()
        deduplicated = []
        
        for rel in relationships:
            # Create unique key
            key = (
                rel.get("source", ""),
                rel.get("target", ""),
                rel.get("type", ""),
                rel.get("relationship", "")
            )
            
            if key not in seen:
                seen.add(key)
                deduplicated.append(rel)
        
        return deduplicated