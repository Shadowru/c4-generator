import ast
import re
from pathlib import Path
from typing import Dict, List, Any, Set, Optional
import logging

logger = logging.getLogger(__name__)

class CodeAnalyzer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.code_patterns = config['analysis']['patterns']
        
    def analyze(self, project_root: Path) -> Dict[str, Any]:
        """Analyze source code structure"""
        results = {
            "services": [],
            "controllers": [],
            "repositories": [],
            "entities": [],
            "endpoints": [],
            "dependencies": [],
            "modules": [],
            "language_stats": {}
        }
        
        # Find source directories
        source_dirs = self._find_source_directories(project_root)
        
        for src_dir in source_dirs:
            # Determine language
            language = self._detect_language(src_dir)
            if not language:
                continue
            
            logger.info(f"Analyzing {language} code in {src_dir}")
            
            # Update language stats
            results["language_stats"][language] = results["language_stats"].get(language, 0) + 1
            
            # Analyze based on language
            if language == "python":
                self._analyze_python(src_dir, results)
            elif language == "java":
                self._analyze_java(src_dir, results)
            elif language == "javascript":
                self._analyze_javascript(src_dir, results)
            elif language == "go":
                self._analyze_go(src_dir, results)
        
        # Detect module boundaries
        results["modules"] = self._detect_modules(results)
        
        return results
    
    def _find_source_directories(self, project_root: Path) -> List[Path]:
        """Find all source directories based on config"""
        source_dirs = []
        patterns = self.config['sources']['code']['directories']
        exclude_patterns = self.config['sources']['code']['exclude_patterns']
        
        for pattern in patterns:
            for path in project_root.glob(pattern):
                if path.is_dir():
                    # Check if directory should be excluded
                    should_exclude = False
                    for exclude in exclude_patterns:
                        if exclude in str(path):
                            should_exclude = True
                            break
                    
                    if not should_exclude:
                        source_dirs.append(path)
        
        return source_dirs
    
    def _detect_language(self, directory: Path) -> Optional[str]:
        """Detect programming language from directory"""
        file_extensions = {}
        
        for file in directory.rglob("*.*"):
            if file.is_file():
                ext = file.suffix.lower()
                if ext in ['.py', '.java', '.js', '.ts', '.go', '.cs']:
                    file_extensions[ext] = file_extensions.get(ext, 0) + 1
        
        if not file_extensions:
            return None
        
        # Get most common extension
        most_common = max(file_extensions.items(), key=lambda x: x[1])
        
        ext_to_lang = {
            '.py': 'python',
            '.java': 'java',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.go': 'go',
            '.cs': 'csharp'
        }
        
        return ext_to_lang.get(most_common[0], None)
    
    def _analyze_python(self, directory: Path, results: Dict[str, Any]):
        """Analyze Python code"""
        for file_path in directory.rglob("*.py"):
            # Skip test files if configured
            if not self.config['analysis']['include_test_code']:
                if "test" in str(file_path) or "spec" in str(file_path):
                    continue
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Parse AST
                tree = ast.parse(content)
                
                # Analyze file based on patterns
                self._analyze_python_file(file_path, tree, content, results)
                
            except Exception as e:
                logger.warning(f"Error analyzing {file_path}: {e}")
    
    def _analyze_python_file(self, file_path: Path, tree: ast.AST, 
                           content: str, results: Dict[str, Any]):
        """Analyze individual Python file"""
        filename = file_path.name
        
        # Check for service patterns
        for pattern in self.code_patterns['service_patterns']['python']:
            if re.match(pattern, filename):
                service_info = self._extract_python_service_info(file_path, tree, content)
                if service_info:
                    results["services"].append(service_info)
                break
        
        # Check for FastAPI/Flask endpoints
        if any(keyword in content for keyword in ["@app.route", "FastAPI", "Flask", "fastapi"]):
            endpoints = self._extract_python_endpoints(content)
            results["endpoints"].extend(endpoints)
        
        # Check for SQLAlchemy/Django models
        if any(keyword in content for keyword in ["Base = declarative_base", "class Meta", "models.Model"]):
            entities = self._extract_python_entities(tree)
            results["entities"].extend(entities)
        
        # Extract imports for dependency analysis
        imports = self._extract_python_imports(tree)
        results["dependencies"].extend(imports)
    
    def _extract_python_service_info(self, file_path: Path, tree: ast.AST, 
                                    content: str) -> Dict[str, Any]:
        """Extract service information from Python file"""
        service_info = {
            "name": file_path.stem,
            "file_path": str(file_path),
            "type": "service",
            "language": "python",
            "methods": [],
            "dependencies": [],
            "endpoints": []
        }
        
        # Find class definitions
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                service_info["class_name"] = node.name
                
                # Extract methods
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        method_info = {
                            "name": item.name,
                            "decorators": [ast.dump(d) for d in item.decorator_list],
                            "args": [arg.arg for arg in item.args.args]
                        }
                        service_info["methods"].append(method_info)
        
        return service_info
    
    def _extract_python_endpoints(self, content: str) -> List[Dict[str, Any]]:
        """Extract REST endpoints from Python code"""
        endpoints = []
        
        # Look for FastAPI/Flask decorators
        endpoint_patterns = [
            r'@app\.route\s*\(\s*["\']([^"\']+)["\'][^)]*\)',
            r'@\w+\.(get|post|put|delete|patch|head|options)\s*\(\s*["\']([^"\']+)["\'][^)]*\)'
        ]
        
        lines = content.split('\n')
        for i, line in enumerate(lines):
            for pattern in endpoint_patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    endpoint = {
                        "path": match.group(1) if len(match.groups()) > 1 else match.group(1),
                        "method": self._extract_http_method(line),
                        "line_number": i + 1
                    }
                    endpoints.append(endpoint)
        
        return endpoints
    
    def _extract_http_method(self, line: str) -> str:
        """Extract HTTP method from line"""
        line_lower = line.lower()
        if 'get' in line_lower:
            return 'GET'
        elif 'post' in line_lower:
            return 'POST'
        elif 'put' in line_lower:
            return 'PUT'
        elif 'delete' in line_lower:
            return 'DELETE'
        elif 'patch' in line_lower:
            return 'PATCH'
        else:
            return 'GET'  # Default
    
    def _extract_python_entities(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract entity definitions from Python code"""
        entities = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                # Check if it's likely an entity/model
                class_doc = ast.get_docstring(node) or ""
                class_name = node.name
                
                # Look for typical ORM patterns
                has_table_attr = False
                has_columns = False
                
                for item in node.body:
                    if isinstance(item, ast.Assign):
                        for target in item.targets:
                            if isinstance(target, ast.Name):
                                if target.id == '__tablename__':
                                    has_table_attr = True
                                elif target.id.lower().endswith('_id') or 'column' in str(item.value).lower():
                                    has_columns = True
                
                if has_table_attr or has_columns:
                    entity_info = {
                        "name": class_name,
                        "type": "entity",
                        "attributes": self._extract_class_attributes(node),
                        "docstring": class_doc
                    }
                    entities.append(entity_info)
        
        return entities
    
    def _extract_class_attributes(self, class_node: ast.ClassDef) -> List[str]:
        """Extract class attributes"""
        attributes = []
        
        for item in class_node.body:
            if isinstance(item, ast.Assign):
                for target in item.targets:
                    if isinstance(target, ast.Name):
                        attributes.append(target.id)
            elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                attributes.append(item.target.id)
        
        return attributes
    
    def _extract_python_imports(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract imports from Python AST"""
        imports = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append({
                        "module": alias.name,
                        "alias": alias.asname,
                        "type": "import"
                    })
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    imports.append({
                        "module": module,
                        "name": alias.name,
                        "alias": alias.asname,
                        "type": "from_import"
                    })
        
        return imports
    
    def _analyze_java(self, directory: Path, results: Dict[str, Any]):
        """Analyze Java code"""
        for file_path in directory.rglob("*.java"):
            if not self.config['analysis']['include_test_code']:
                if "Test" in file_path.name or "test/" in str(file_path):
                    continue
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                filename = file_path.name
                
                # Check for service patterns
                for pattern in self.code_patterns['service_patterns']['java']:
                    if re.match(pattern, filename):
                        service_info = self._extract_java_service_info(file_path, content)
                        if service_info:
                            results["services"].append(service_info)
                        break
                
                # Check for Spring annotations
                spring_annotations = ["@RestController", "@Controller", "@Service", "@Repository", "@Component"]
                for annotation in spring_annotations:
                    if annotation in content:
                        component_info = self._extract_java_component_info(file_path, content, annotation)
                        if component_info:
                            results["controllers" if "Controller" in annotation else "services"].append(component_info)
                
                # Extract endpoints
                if "@RequestMapping" in content or "@GetMapping" in content or "@PostMapping" in content:
                    endpoints = self._extract_java_endpoints(content)
                    results["endpoints"].extend(endpoints)
                
                # Extract entities
                if "@Entity" in content or "@Table" in content:
                    entity_info = self._extract_java_entity_info(file_path, content)
                    if entity_info:
                        results["entities"].append(entity_info)
                
                # Extract dependencies
                imports = self._extract_java_imports(content)
                results["dependencies"].extend(imports)
                
            except Exception as e:
                logger.warning(f"Error analyzing Java file {file_path}: {e}")
    
    def _extract_java_service_info(self, file_path: Path, content: str) -> Dict[str, Any]:
        """Extract Java service information"""
        # Extract package
        package_match = re.search(r'package\s+([^;]+);', content)
        package = package_match.group(1).strip() if package_match else ""
        
        # Extract class name
        class_match = re.search(r'class\s+(\w+)', content)
        if not class_match:
            class_match = re.search(r'interface\s+(\w+)', content)
        
        class_name = class_match.group(1) if class_match else file_path.stem
        
        service_info = {
            "name": class_name,
            "file_path": str(file_path),
            "type": "service",
            "language": "java",
            "package": package,
            "annotations": [],
            "methods": []
        }
        
        # Extract annotations
        annotation_pattern = r'@(\w+)'
        service_info["annotations"] = re.findall(annotation_pattern, content)
        
        # Extract method signatures
        method_pattern = r'(public|private|protected)\s+(\w+\s+)*(\w+)\s*\([^)]*\)'
        method_matches = re.finditer(method_pattern, content)
        
        for match in method_matches:
            method_info = {
                "signature": match.group(0).strip(),
                "modifiers": match.group(1) if match.groups() else "public"
            }
            service_info["methods"].append(method_info)
        
        return service_info
    
    def _extract_java_component_info(self, file_path: Path, content: str, annotation: str) -> Dict[str, Any]:
        """Extract Java component information"""
        component_info = self._extract_java_service_info(file_path, content)
        component_info["type"] = annotation.replace("@", "").lower()
        return component_info
    
    def _extract_java_endpoints(self, content: str) -> List[Dict[str, Any]]:
        """Extract Java REST endpoints"""
        endpoints = []
        
        # Look for Spring MVC annotations
        patterns = [
            r'@(GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping|RequestMapping)\s*\(\s*["\']([^"\']+)["\']',
            r'@RequestMapping\s*\([^)]*value\s*=\s*["\']([^"\']+)["\']'
        ]
        
        lines = content.split('\n')
        for i, line in enumerate(lines):
            for pattern in patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    if match.lastindex >= 2:
                        endpoint = {
                            "path": match.group(2),
                            "method": self._extract_java_http_method(match.group(0)),
                            "line_number": i + 1
                        }
                        endpoints.append(endpoint)
                    elif match.lastindex == 1:
                        endpoint = {
                            "path": match.group(1),
                            "method": self._extract_java_http_method(match.group(0)),
                            "line_number": i + 1
                        }
                        endpoints.append(endpoint)
        
        return endpoints
    
    def _extract_java_http_method(self, annotation: str) -> str:
        """Extract HTTP method from Java annotation"""
        if "GetMapping" in annotation:
            return "GET"
        elif "PostMapping" in annotation:
            return "POST"
        elif "PutMapping" in annotation:
            return "PUT"
        elif "DeleteMapping" in annotation:
            return "DELETE"
        elif "PatchMapping" in annotation:
            return "PATCH"
        elif "RequestMapping" in annotation:
            if "method" in annotation:
                method_match = re.search(r'method\s*=\s*RequestMethod\.(\w+)', annotation)
                if method_match:
                    return method_match.group(1).upper()
            return "GET"  # Default for RequestMapping
        return "GET"
    
    def _extract_java_entity_info(self, file_path: Path, content: str) -> Dict[str, Any]:
        """Extract Java entity information"""
        entity_info = {
            "name": file_path.stem,
            "file_path": str(file_path),
            "type": "entity",
            "language": "java",
            "fields": [],
            "annotations": []
        }
        
        # Extract annotations
        annotation_pattern = r'@(\w+)'
        entity_info["annotations"] = re.findall(annotation_pattern, content)
        
        # Extract fields (simplified)
        field_pattern = r'(private|protected|public)\s+(\w+)\s+(\w+)\s*;'
        field_matches = re.finditer(field_pattern, content)
        
        for match in field_matches:
            field_info = {
                "modifier": match.group(1),
                "type": match.group(2),
                "name": match.group(3)
            }
            entity_info["fields"].append(field_info)
        
        return entity_info
    
    def _extract_java_imports(self, content: str) -> List[Dict[str, Any]]:
        """Extract imports from Java code"""
        imports = []
        
        import_pattern = r'import\s+([^;]+);'
        import_matches = re.finditer(import_pattern, content)
        
        for match in import_matches:
            import_statement = match.group(1).strip()
            imports.append({
                "import": import_statement,
                "type": "java_import"
            })
        
        return imports
    
    def _analyze_javascript(self, directory: Path, results: Dict[str, Any]):
        """Analyze JavaScript/TypeScript code"""
        for file_path in directory.rglob("*.js"):
            if not self.config['analysis']['include_test_code']:
                if "test" in str(file_path) or "spec" in str(file_path):
                    continue
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                filename = file_path.name
                
                # Check for Express/Node.js patterns
                if "express" in content.lower() or "require('express')" in content:
                    service_info = {
                        "name": file_path.stem,
                        "file_path": str(file_path),
                        "type": "service",
                        "language": "javascript",
                        "framework": "express"
                    }
                    results["services"].append(service_info)
                
                # Check for endpoints
                if "app.get" in content or "app.post" in content or "app.route" in content:
                    endpoints = self._extract_javascript_endpoints(content)
                    results["endpoints"].extend(endpoints)
                
            except Exception as e:
                logger.debug(f"Error analyzing JavaScript file {file_path}: {e}")
    
    def _extract_javascript_endpoints(self, content: str) -> List[Dict[str, Any]]:
        """Extract JavaScript/Node.js endpoints"""
        endpoints = []
        
        patterns = [
            r'app\.(get|post|put|delete|patch)\s*\(\s*["\']([^"\']+)["\']',
            r'app\.route\s*\(\s*["\']([^"\']+)["\']'
        ]
        
        lines = content.split('\n')
        for i, line in enumerate(lines):
            for pattern in patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    if len(match.groups()) >= 2:
                        endpoint = {
                            "path": match.group(2),
                            "method": match.group(1).upper(),
                            "line_number": i + 1
                        }
                        endpoints.append(endpoint)
        
        return endpoints
    
    def _analyze_go(self, directory: Path, results: Dict[str, Any]):
        """Analyze Go code"""
        for file_path in directory.rglob("*.go"):
            if not self.config['analysis']['include_test_code']:
                if "_test.go" in str(file_path):
                    continue
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                filename = file_path.name
                
                # Check for Go HTTP handlers
                if "http.HandleFunc" in content or "HandleFunc" in content:
                    service_info = {
                        "name": file_path.stem,
                        "file_path": str(file_path),
                        "type": "service",
                        "language": "go"
                    }
                    results["services"].append(service_info)
                
                # Extract function definitions
                func_pattern = r'func\s+(\w+)\s*\([^)]*\)'
                func_matches = re.finditer(func_pattern, content)
                
                for match in func_matches:
                    func_name = match.group(1)
                    if any(keyword in func_name.lower() for keyword in ['handler', 'controller', 'service']):
                        results["services"].append({
                            "name": func_name,
                            "file_path": str(file_path),
                            "type": "function",
                            "language": "go"
                        })
                
            except Exception as e:
                logger.debug(f"Error analyzing Go file {file_path}: {e}")
    
    def _detect_modules(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect logical modules from code structure"""
        modules = []
        
        # Group services by common prefixes
        service_groups = {}
        for service in results["services"]:
            file_path = service.get("file_path", "")
            # Extract module from path (e.g., "com.example.module" from package)
            parts = file_path.split('/')
            if len(parts) > 2:
                module_name = parts[-2]  # Parent directory as module
            else:
                module_name = "default"
            
            if module_name not in service_groups:
                service_groups[module_name] = []
            service_groups[module_name].append(service)
        
        # Create module definitions
        for module_name, services in service_groups.items():
            module = {
                "name": module_name,
                "services": services,
                "type": "module"
            }
            modules.append(module)
        
        return modules