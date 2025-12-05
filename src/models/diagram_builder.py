from typing import Dict, List, Any
import logging
from .c4_models import *

logger = logging.getLogger(__name__)

class DiagramBuilder:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
    def build_models(self, analysis_results: Dict[str, Any]) -> Dict[str, C4Model]:
        """Build C4 models from analysis results"""
        models = {}
        
        # Build context level diagram
        context_model = self._build_context_model(analysis_results)
        models["context"] = context_model
        
        # Build container level diagram
        container_model = self._build_container_model(analysis_results)
        models["container"] = container_model
        
        # Build component level diagram
        component_model = self._build_component_model(analysis_results)
        models["component"] = component_model
        
        # Build code level diagram
        code_model = self._build_code_model(analysis_results)
        models["code"] = code_model
        
        return models
    
    def _build_context_model(self, analysis_results: Dict[str, Any]) -> C4Model:
        """Build Context Level (Level 1) diagram"""
        model = C4Model(level=C4Level.CONTEXT)
        
        # Add main system
        main_system = System(
            id="system_main",
            name="Main System",
            description="The main software system under analysis",
            technology=self._extract_main_technologies(analysis_results)
        )
        model.add_element(main_system)
        
        # Add users/actors
        model.add_element(Person(
            id="user_end_user",
            name="End User",
            description="User of the system",
            role="user"
        ))
        
        model.add_element(Person(
            id="user_admin",
            name="Administrator",
            description="System administrator",
            role="admin"
        ))
        
        # Add external systems
        external_systems = self._identify_external_systems(analysis_results)
        for i, (sys_name, sys_info) in enumerate(external_systems.items()):
            ext_system = ExternalSystem(
                id=f"external_{sys_name.lower().replace(' ', '_')}",
                name=sys_name,
                description=sys_info.get("description", ""),
                technology=sys_info.get("technology", []),
                api_type=sys_info.get("api_type", "REST")
            )
            model.add_element(ext_system)
        
        # Add relationships
        model.add_relationship(Relationship(
            source_id="user_end_user",
            target_id="system_main",
            description="Uses",
            protocol="HTTPS"
        ))
        
        model.add_relationship(Relationship(
            source_id="user_admin",
            target_id="system_main",
            description="Administers",
            protocol="HTTPS"
        ))
        
        # Add relationships with external systems
        for ext_sys in external_systems:
            ext_id = f"external_{ext_sys.lower().replace(' ', '_')}"
            model.add_relationship(Relationship(
                source_id="system_main",
                target_id=ext_id,
                description="Integrates with",
                protocol="API"
            ))
        
        return model
    
    def _build_container_model(self, analysis_results: Dict[str, Any]) -> C4Model:
        """Build Container Level (Level 2) diagram"""
        model = C4Model(level=C4Level.CONTAINER)
        
        # Create containers from Docker services
        docker_services = analysis_results.get("docker", {}).get("services", [])
        for service in docker_services:
            container = self._create_container_from_service(service)
            if container:
                model.add_element(container)
        
        # Create containers from code modules
        code_modules = analysis_results.get("code", {}).get("modules", [])
        for module in code_modules:
            # Check if this module already has a Docker container
            module_name = module.get("name", "")
            existing_container = self._find_container_by_name(model, module_name)
            if not existing_container:
                container = self._create_container_from_module(module)
                if container:
                    model.add_element(container)
        
        # Add databases
        databases = self._identify_databases(analysis_results)
        for db_name, db_info in databases.items():
            database = Database(
                id=f"db_{db_name.lower().replace(' ', '_')}",
                name=db_name,
                description=db_info.get("description", f"{db_name} database"),
                technology=db_info.get("technology", []),
                schema=db_info.get("schema", "")
            )
            model.add_element(database)
        
        # Add external systems
        external_systems = self._identify_external_systems(analysis_results)
        for sys_name, sys_info in external_systems.items():
            ext_system = ExternalSystem(
                id=f"external_{sys_name.lower().replace(' ', '_')}",
                name=sys_name,
                description=sys_info.get("description", ""),
                technology=sys_info.get("technology", []),
                api_type=sys_info.get("api_type", "REST")
            )
            model.add_element(ext_system)
        
        # Add relationships from analysis
        relationships = analysis_results.get("relationships", [])
        for rel in relationships:
            source_id = self._map_to_container_id(rel.get("source"), model)
            target_id = self._map_to_container_id(rel.get("target"), model)
            
            if source_id and target_id:
                model.add_relationship(Relationship(
                    source_id=source_id,
                    target_id=target_id,
                    description=rel.get("description", ""),
                    protocol=rel.get("protocol", ""),
                    technology=rel.get("technology", [])
                ))
        
        # Add system boundary
        model.add_to_boundary("System Boundary", "system_main")
        
        return model
    
    def _create_container_from_service(self, service: Dict[str, Any]) -> Optional[Container]:
        """Create C4 Container from Docker service"""
        service_name = service.get("name", "")
        if not service_name:
            return None
        
        container = Container(
            id=f"container_{service_name}",
            name=service_name,
            description=service.get("description", f"{service_name} service"),
            technology=self._extract_service_technology(service),
            ports=service.get("ports", []),
            protocol=self._detect_service_protocol(service)
        )
        
        return container
    
    def _create_container_from_module(self, module: Dict[str, Any]) -> Optional[Container]:
        """Create C4 Container from code module"""
        module_name = module.get("name", "")
        if not module_name:
            return None
        
        container = Container(
            id=f"container_{module_name}",
            name=module_name,
            description=f"{module_name} module",
            technology=self._extract_module_technology(module),
            ports=[8080],  # Default port for web services
            protocol="HTTP"
        )
        
        return container
    
    def _find_container_by_name(self, model: C4Model, name: str) -> Optional[Container]:
        """Find container by name in model"""
        for element in model.elements.values():
            if isinstance(element, Container) and element.name == name:
                return element
        return None
    
    def _map_to_container_id(self, name: str, model: C4Model) -> Optional[str]:
        """Map component name to container ID"""
        if not name:
            return None
        
        # Try exact match
        for element in model.elements.values():
            if element.name == name:
                return element.id
        
        # Try partial match
        name_lower = name.lower()
        for element in model.elements.values():
            if name_lower in element.name.lower() or element.name.lower() in name_lower:
                return element.id
        
        # Check if it's a known external system
        if any(name.lower() in ext for ext in ["payment", "auth", "email", "sms"]):
            return f"external_{name.lower().replace(' ', '_')}"
        
        return None
    
    def _extract_main_technologies(self, analysis_results: Dict[str, Any]) -> List[str]:
        """Extract main technologies from analysis"""
        technologies = set()
        
        # From code analysis
        lang_stats = analysis_results.get("code", {}).get("language_stats", {})
        for lang in lang_stats:
            technologies.add(lang.capitalize())
        
        # From Docker services
        docker_services = analysis_results.get("docker", {}).get("services", [])
        for service in docker_services:
            tech = service.get("technology", [])
            if tech:
                technologies.update(tech)
        
        return list(technologies)
    
    def _identify_external_systems(self, analysis_results: Dict[str, Any]) -> Dict[str, Dict]:
        """Identify external systems from analysis"""
        external_systems = {}
        
        # From code dependencies
        dependencies = analysis_results.get("code", {}).get("dependencies", [])
        for dep in dependencies:
            dep_module = dep.get("module", "")
            if self._is_external_service(dep_module):
                external_systems[dep_module] = {
                    "description": f"External {dep_module} service",
                    "technology": [dep.get("technology", "Unknown")],
                    "api_type": "REST"
                }
        
        # From Terraform resources
        resources = analysis_results.get("terraform", {}).get("resources", [])
        for resource in resources:
            if resource.get("type", "").startswith("aws_"):
                external_systems["AWS"] = {
                    "description": "Amazon Web Services",
                    "technology": ["AWS"],
                    "api_type": "Cloud API"
                }
            elif resource.get("type", "").startswith("google_"):
                external_systems["Google Cloud"] = {
                    "description": "Google Cloud Platform",
                    "technology": ["GCP"],
                    "api_type": "Cloud API"
                }
        
        return external_systems
    
    def _is_external_service(self, module: str) -> bool:
        """Check if module represents an external service"""
        external_indicators = [
            "payment", "stripe", "paypal", "twilio", "sendgrid",
            "auth0", "okta", "aws", "google", "azure", "s3",
            "slack", "github", "gitlab", "jira"
        ]
        
        module_lower = module.lower()
        return any(indicator in module_lower for indicator in external_indicators)
    
    def _identify_databases(self, analysis_results: Dict[str, Any]) -> Dict[str, Dict]:
        """Identify databases from analysis"""
        databases = {}
        
        # From Docker services
        docker_services = analysis_results.get("docker", {}).get("services", [])
        for service in docker_services:
            service_type = service.get("service_type", "")
            if "database" in service_type.lower():
                db_name = service.get("name", "")
                databases[db_name] = {
                    "description": f"{db_name} database",
                    "technology": service.get("technology", []),
                    "schema": service.get("schema", "")
                }
        
        # From Terraform resources
        resources = analysis_results.get("terraform", {}).get("resources", [])
        for resource in resources:
            if resource.get("category") == "database":
                db_name = resource.get("name", "")
                databases[db_name] = {
                    "description": f"{db_name} database",
                    "technology": [resource.get("provider", "Unknown")],
                    "schema": resource.get("schema", "")
                }
        
        return databases
    
    def _extract_service_technology(self, service: Dict[str, Any]) -> List[str]:
        """Extract technology from Docker service"""
        tech = []
        image = service.get("image", "")
        
        if "postgres" in image.lower():
            tech.append("PostgreSQL")
        elif "mysql" in image.lower():
            tech.append("MySQL")
        elif "redis" in image.lower():
            tech.append("Redis")
        elif "nginx" in image.lower():
            tech.append("Nginx")
        elif "node" in image.lower():
            tech.append("Node.js")
        elif "python" in image.lower():
            tech.append("Python")
        elif "java" in image.lower():
            tech.append("Java")
        
        return tech
    
    def _extract_module_technology(self, module: Dict[str, Any]) -> List[str]:
        """Extract technology from code module"""
        services = module.get("services", [])
        tech = set()
        
        for service in services:
            lang = service.get("language", "").capitalize()
            if lang:
                tech.add(lang)
        
        return list(tech)
    
    def _detect_service_protocol(self, service: Dict[str, Any]) -> str:
        """Detect protocol from service configuration"""
        ports = service.get("ports", [])
        
        for port in ports:
            if isinstance(port, str) and ":" in port:
                port_num = port.split(":")[1]
                if port_num in ["443", "8443"]:
                    return "HTTPS"
                elif port_num in ["80", "8080", "8000"]:
                    return "HTTP"
                elif port_num == "5432":
                    return "PostgreSQL"
                elif port_num == "3306":
                    return "MySQL"
                elif port_num == "6379":
                    return "Redis"
                elif port_num == "9092":
                    return "Kafka"
        
        return "HTTP"  # Default
    
    def _build_component_model(self, analysis_results: Dict[str, Any]) -> C4Model:
        """Build Component Level (Level 3) diagram"""
        model = C4Model(level=C4Level.COMPONENT)
        
        # Extract components from code analysis
        code_services = analysis_results.get("code", {}).get("services", [])
        code_controllers = analysis_results.get("code", {}).get("controllers", [])
        code_repositories = analysis_results.get("code", {}).get("repositories", [])
        
        # Group components by container
        containers = {}
        
        for service in code_services:
            container_name = self._determine_container_for_service(service, analysis_results)
            if container_name not in containers:
                containers[container_name] = []
            containers[container_name].append({
                "type": "service",
                "data": service
            })
        
        for controller in code_controllers:
            container_name = self._determine_container_for_service(controller, analysis_results)
            if container_name not in containers:
                containers[container_name] = []
            containers[container_name].append({
                "type": "controller",
                "data": controller
            })
        
        # Create components for each container
        for container_name, components in containers.items():
            # Create container element
            container_id = f"container_{container_name}"
            container = Container(
                id=container_id,
                name=container_name,
                description=f"{container_name} container"
            )
            model.add_element(container)
            
            # Add container to boundary
            model.add_to_boundary(container_name, container_id)
            
            # Create components inside container
            for comp_data in components:
                comp_type = comp_data["type"]
                comp_info = comp_data["data"]
                
                component = Component(
                    id=f"component_{container_name}_{comp_info.get('name', 'unknown')}",
                    name=comp_info.get("name", "Unknown"),
                    description=f"{comp_type}: {comp_info.get('description', '')}",
                    container_id=container_id,
                    language=comp_info.get("language", ""),
                    technology=comp_info.get("technology", [])
                )
                model.add_element(component)
                
                # Add component to container boundary
                model.add_to_boundary(container_name, component.id)
        
        # Add relationships between components
        relationships = analysis_results.get("relationships", [])
        for rel in relationships:
            source_type = rel.get("source_type", "")
            target_type = rel.get("target_type", "")
            
            if source_type == "code" and target_type == "code":
                source_id = self._map_to_component_id(rel.get("source"), model)
                target_id = self._map_to_component_id(rel.get("target"), model)
                
                if source_id and target_id:
                    model.add_relationship(Relationship(
                        source_id=source_id,
                        target_id=target_id,
                        description=rel.get("description", ""),
                        protocol=rel.get("protocol", "")
                    ))
        
        return model
    
    def _determine_container_for_service(self, service: Dict[str, Any], 
                                       analysis_results: Dict[str, Any]) -> str:
        """Determine which container a service belongs to"""
        service_name = service.get("name", "")
        
        # Try to match with Docker service
        docker_services = analysis_results.get("docker", {}).get("services", [])
        for docker_service in docker_services:
            docker_name = docker_service.get("name", "")
            if service_name.lower() in docker_name.lower() or docker_name.lower() in service_name.lower():
                return docker_name
        
        # Try to match with module
        code_modules = analysis_results.get("code", {}).get("modules", [])
        for module in code_modules:
            module_name = module.get("name", "")
            if service_name.lower().startswith(module_name.lower()):
                return module_name
        
        # Default to service name
        return service_name.split('_')[0] if '_' in service_name else service_name
    
    def _map_to_component_id(self, name: str, model: C4Model) -> Optional[str]:
        """Map service name to component ID"""
        if not name:
            return None
        
        # Try exact match
        for element in model.elements.values():
            if isinstance(element, Component) and element.name == name:
                return element.id
        
        # Try partial match
        name_lower = name.lower()
        for element in model.elements.values():
            if isinstance(element, Component) and name_lower in element.name.lower():
                return element.id
        
        return None
    
    def _build_code_model(self, analysis_results: Dict[str, Any]) -> C4Model:
        """Build Code Level (Level 4) diagram - detailed class diagram"""
        model = C4Model(level=C4Level.CODE)
        
        # Extract detailed code structure
        code_data = analysis_results.get("code", {})
        
        # Create elements for each service/class
        services = code_data.get("services", [])
        controllers = code_data.get("controllers", [])
        repositories = code_data.get("repositories", [])
        entities = code_data.get("entities", [])
        
        all_components = services + controllers + repositories + entities
        
        for comp in all_components:
            comp_type = self._determine_component_type(comp)
            
            component = Component(
                id=f"code_{comp.get('name', 'unknown').lower().replace(' ', '_')}",
                name=comp.get("name", "Unknown"),
                description=f"{comp_type}: {comp.get('description', '')}",
                language=comp.get("language", ""),
                technology=[comp.get("language", "").capitalize()],
                metadata={
                    "type": comp_type,
                    "methods": comp.get("methods", []),
                    "annotations": comp.get("annotations", []),
                    "file_path": comp.get("file_path", "")
                }
            )
            model.add_element(component)
        
        # Group by package/module
        for comp in all_components:
            file_path = comp.get("file_path", "")
            if file_path:
                # Extract package/module from path
                parts = file_path.split('/')
                if len(parts) > 2:
                    package = parts[-2]  # Parent directory as package
                    if package not in model.boundaries:
                        model.boundaries[package] = []
                    
                    comp_id = f"code_{comp.get('name', 'unknown').lower().replace(' ', '_')}"
                    model.add_to_boundary(package, comp_id)
        
        # Add relationships
        relationships = analysis_results.get("relationships", [])
        for rel in relationships:
            if rel.get("type") in ["code_dependency", "import"]:
                source_id = self._map_to_code_element_id(rel.get("source"), model)
                target_id = self._map_to_code_element_id(rel.get("target"), model)
                
                if source_id and target_id:
                    model.add_relationship(Relationship(
                        source_id=source_id,
                        target_id=target_id,
                        description=rel.get("description", ""),
                        protocol="import"
                    ))
        
        return model
    
    def _determine_component_type(self, component: Dict[str, Any]) -> str:
        """Determine the type of code component"""
        if "Service" in component.get("name", ""):
            return "service"
        elif "Controller" in component.get("name", ""):
            return "controller"
        elif "Repository" in component.get("name", ""):
            return "repository"
        elif "Entity" in component.get("name", "") or "Model" in component.get("name", ""):
            return "entity"
        else:
            return "class"
    
    def _map_to_code_element_id(self, name: str, model: C4Model) -> Optional[str]:
        """Map name to code element ID"""
        if not name:
            return None
        
        # Try to find matching element
        for element in model.elements.values():
            element_name = element.name.lower().replace('_', '').replace('-', '')
            search_name = name.lower().replace('_', '').replace('-', '')
            
            if search_name in element_name or element_name in search_name:
                return element.id
        
        return None