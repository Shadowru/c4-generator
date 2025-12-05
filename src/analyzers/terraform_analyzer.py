import hcl2
import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)

class TerraformAnalyzer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
    def analyze(self, project_root: Path) -> Dict[str, Any]:
        """Analyze Terraform configurations"""
        results = {
            "resources": [],
            "modules": [],
            "providers": [],
            "variables": [],
            "outputs": [],
            "data_sources": [],
            "dependencies": []
        }
        
        # Find Terraform files
        terraform_files = self._find_terraform_files(project_root)
        
        for tf_file in terraform_files:
            self._analyze_terraform_file(tf_file, results)
        
        # Detect resource dependencies
        results["dependencies"] = self._detect_resource_dependencies(results)
        
        return results
    
    def _find_terraform_files(self, project_root: Path) -> List[Path]:
        """Find Terraform configuration files"""
        terraform_files = []
        
        # Look for Terraform directories
        for dir_pattern in self.config['sources']['terraform']['directories']:
            for path in project_root.glob(dir_pattern):
                if path.is_dir():
                    # Find .tf files in directory
                    for tf_file in path.rglob("*.tf"):
                        terraform_files.append(tf_file)
        
        # Also look for individual .tf files
        for file_pattern in self.config['sources']['terraform']['files']:
            for path in project_root.rglob(file_pattern):
                if path.is_file() and path not in terraform_files:
                    terraform_files.append(path)
        
        return terraform_files
    
    def _analyze_terraform_file(self, tf_file: Path, results: Dict[str, Any]):
        """Analyze individual Terraform file"""
        try:
            with open(tf_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse HCL2
            parsed = hcl2.loads(content)
            
            # Extract resources
            if 'resource' in parsed:
                for resource_type, resources in parsed['resource'].items():
                    for resource_name, resource_config in resources.items():
                        resource_info = self._extract_resource_info(
                            resource_type, resource_name, resource_config, tf_file
                        )
                        results["resources"].append(resource_info)
            
            # Extract modules
            if 'module' in parsed:
                for module_name, module_config in parsed['module'].items():
                    module_info = self._extract_module_info(module_name, module_config, tf_file)
                    results["modules"].append(module_info)
            
            # Extract providers
            if 'provider' in parsed:
                for provider_name, provider_config in parsed['provider'].items():
                    provider_info = self._extract_provider_info(provider_name, provider_config, tf_file)
                    results["providers"].append(provider_info)
            
            # Extract variables
            if 'variable' in parsed:
                for var_name, var_config in parsed['variable'].items():
                    var_info = self._extract_variable_info(var_name, var_config, tf_file)
                    results["variables"].append(var_info)
            
            # Extract outputs
            if 'output' in parsed:
                for output_name, output_config in parsed['output'].items():
                    output_info = self._extract_output_info(output_name, output_config, tf_file)
                    results["outputs"].append(output_info)
            
            # Extract data sources
            if 'data' in parsed:
                for data_type, data_items in parsed['data'].items():
                    for data_name, data_config in data_items.items():
                        data_info = self._extract_data_source_info(data_type, data_name, data_config, tf_file)
                        results["data_sources"].append(data_info)
            
            logger.info(f"Analyzed Terraform file: {tf_file}")
            
        except Exception as e:
            logger.error(f"Error analyzing Terraform file {tf_file}: {e}")
    
    def _extract_resource_info(self, resource_type: str, resource_name: str,
                              resource_config: Dict, source_file: Path) -> Dict[str, Any]:
        """Extract resource information"""
        resource_info = {
            "id": f"{resource_type}.{resource_name}",
            "type": resource_type,
            "name": resource_name,
            "source_file": str(source_file),
            "config": resource_config,
            "category": self._categorize_resource(resource_type),
            "provider": self._extract_provider_from_type(resource_type)
        }
        
        return resource_info
    
    def _categorize_resource(self, resource_type: str) -> str:
        """Categorize resource by type"""
        resource_type_lower = resource_type.lower()
        
        categories = {
            "compute": ["aws_instance", "google_compute_instance", "azurerm_virtual_machine",
                       "aws_lambda_function", "google_cloudfunctions_function"],
            "database": ["aws_rds_cluster", "aws_dynamodb_table", "google_sql_database_instance",
                        "azurerm_sql_database", "aws_elasticache_cluster"],
            "networking": ["aws_vpc", "aws_subnet", "aws_security_group", "google_compute_network",
                          "azurerm_virtual_network", "aws_route53_record"],
            "storage": ["aws_s3_bucket", "google_storage_bucket", "azurerm_storage_account",
                       "aws_ebs_volume"],
            "kubernetes": ["kubernetes_deployment", "kubernetes_service", "helm_release"],
            "monitoring": ["aws_cloudwatch_metric_alarm", "google_monitoring_alert_policy"],
            "security": ["aws_iam_role", "google_service_account", "azurerm_role_assignment"]
        }
        
        for category, patterns in categories.items():
            for pattern in patterns:
                if pattern in resource_type_lower:
                    return category
        
        return "other"
    
    def _extract_provider_from_type(self, resource_type: str) -> str:
        """Extract provider name from resource type"""
        if resource_type.startswith("aws_"):
            return "aws"
        elif resource_type.startswith("google_"):
            return "google"
        elif resource_type.startswith("azurerm_"):
            return "azure"
        elif resource_type.startswith("kubernetes_"):
            return "kubernetes"
        elif resource_type.startswith("helm_"):
            return "helm"
        else:
            return "unknown"
    
    def _extract_module_info(self, module_name: str, module_config: Dict,
                            source_file: Path) -> Dict[str, Any]:
        """Extract module information"""
        module_info = {
            "name": module_name,
            "source_file": str(source_file),
            "source": module_config.get('source', ''),
            "version": module_config.get('version', ''),
            "variables": {k: v for k, v in module_config.items() 
                         if k not in ['source', 'version']}
        }
        return module_info
    
    def _extract_provider_info(self, provider_name: str, provider_config: Dict,
                              source_file: Path) -> Dict[str, Any]:
        """Extract provider information"""
        provider_info = {
            "name": provider_name,
            "source_file": str(source_file),
            "config": provider_config
        }
        return provider_info
    
    def _extract_variable_info(self, var_name: str, var_config: Dict,
                              source_file: Path) -> Dict[str, Any]:
        """Extract variable information"""
        var_info = {
            "name": var_name,
            "source_file": str(source_file),
            "type": var_config.get('type', 'any'),
            "default": var_config.get('default'),
            "description": var_config.get('description', ''),
            "sensitive": var_config.get('sensitive', False)
        }
        return var_info
    
    def _extract_output_info(self, output_name: str, output_config: Dict,
                            source_file: Path) -> Dict[str, Any]:
        """Extract output information"""
        output_info = {
            "name": output_name,
            "source_file": str(source_file),
            "value": output_config.get('value', ''),
            "description": output_config.get('description', ''),
            "sensitive": output_config.get('sensitive', False)
        }
        return output_info
    
    def _extract_data_source_info(self, data_type: str, data_name: str,
                                 data_config: Dict, source_file: Path) -> Dict[str, Any]:
        """Extract data source information"""
        data_info = {
            "id": f"data.{data_type}.{data_name}",
            "type": data_type,
            "name": data_name,
            "source_file": str(source_file),
            "config": data_config
        }
        return data_info
    
    def _detect_resource_dependencies(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect dependencies between Terraform resources"""
        dependencies = []
        resources_by_id = {r["id"]: r for r in results["resources"]}
        
        def find_references(value, path=""):
            """Recursively find references in Terraform values"""
            references = []
            
            if isinstance(value, str):
                # Look for ${...} or var. or resource. references
                ref_pattern = r'\$\{([^}]+)\}|(\b(var|local|module|resource|data)\.[\w\.\-_]+)'
                matches = re.findall(ref_pattern, value)
                for match in matches:
                    ref = match[0] if match[0] else match[1]
                    if ref and not ref.startswith("${"):
                        references.append(ref)
                    elif ref:
                        # Remove ${ and }
                        clean_ref = ref[2:-1]
                        references.append(clean_ref)
            
            elif isinstance(value, dict):
                for k, v in value.items():
                    references.extend(find_references(v, f"{path}.{k}" if path else k))
            
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    references.extend(find_references(item, f"{path}[{i}]" if path else f"[{i}]"))
            
            return references
        
        # Analyze each resource for dependencies
        for resource in results["resources"]:
            resource_id = resource["id"]
            config = resource.get("config", {})
            
            # Find all references in resource configuration
            all_references = find_references(config)
            
            for ref in all_references:
                # Parse reference to find target resource
                target_resource = self._parse_reference(ref, resources_by_id)
                if target_resource:
                    dependencies.append({
                        "source": resource_id,
                        "target": target_resource,
                        "type": "terraform_dependency",
                        "relationship": "depends_on",
                        "reference": ref
                    })
        
        # Also check module dependencies
        for module in results["modules"]:
            module_name = module["name"]
            config = module.get("variables", {})
            
            all_references = find_references(config)
            for ref in all_references:
                if ref.startswith("var."):
                    var_name = ref[4:]
                    # Find which resource outputs this variable
                    for output in results["outputs"]:
                        if output["name"] == var_name:
                            dependencies.append({
                                "source": f"module.{module_name}",
                                "target": f"output.{var_name}",
                                "type": "module_dependency",
                                "relationship": "uses_output"
                            })
        
        return dependencies
    
    def _parse_reference(self, reference: str, resources_by_id: Dict[str, Any]) -> Optional[str]:
        """Parse Terraform reference to find target resource"""
        if reference.startswith("aws_"):
            # Might be a resource type reference
            parts = reference.split('.')
            if len(parts) >= 2:
                potential_id = f"{parts[0]}.{parts[1]}"
                if potential_id in resources_by_id:
                    return potential_id
        
        elif reference.startswith("resource."):
            # Format: resource.TYPE.NAME
            parts = reference.split('.')
            if len(parts) >= 3:
                potential_id = f"{parts[1]}.{parts[2]}"
                if potential_id in resources_by_id:
                    return potential_id
        
        elif reference.startswith("data."):
            # Data source reference
            parts = reference.split('.')
            if len(parts) >= 3:
                return f"data.{parts[1]}.{parts[2]}"
        
        return None