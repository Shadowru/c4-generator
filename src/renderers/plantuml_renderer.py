from typing import Dict, List, Any
from ..models.c4_models import *
import logging

logger = logging.getLogger(__name__)

class PlantUMLRenderer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.plantuml_config = config.get('output', {}).get('plantuml', {})
        
    def render(self, model: C4Model, level: str = "container") -> str:
        """Render C4 model as PlantUML diagram"""
        if level == "context":
            return self._render_context_diagram(model)
        elif level == "container":
            return self._render_container_diagram(model)
        elif level == "component":
            return self._render_component_diagram(model)
        elif level == "code":
            return self._render_code_diagram(model)
        else:
            return self._render_generic_diagram(model)
    
    def _render_context_diagram(self, model: C4Model) -> str:
        """Render Context Level diagram"""
        lines = [
            "@startuml",
            "!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Context.puml",
            "",
            "title System Context Diagram",
            ""
        ]
        
        # Add theme if specified
        theme = self.plantuml_config.get('theme')
        if theme:
            lines.append(f"!theme {theme}")
            lines.append("")
        
        # Add elements
        for element in model.elements.values():
            if isinstance(element, Person):
                lines.append(f'Person({element.id}, "{element.name}", "{element.description}")')
            elif isinstance(element, System):
                lines.append(f'System({element.id}, "{element.name}", "{element.description}")')
            elif isinstance(element, ExternalSystem):
                lines.append(f'System_Ext({element.id}, "{element.name}", "{element.description}")')
        
        lines.append("")
        
        # Add relationships
        for relationship in model.relationships:
            lines.append(f'Rel({relationship.source_id}, {relationship.target_id}, '
                        f'"{relationship.description}", "{relationship.protocol}")')
        
        # Add boundaries if any
        if model.boundaries:
            lines.append("")
            for boundary_name, element_ids in model.boundaries.items():
                lines.append(f'System_Boundary({boundary_name.lower().replace(" ", "_")}, "{boundary_name}") {{')
                for elem_id in element_ids:
                    elem = model.get_element(elem_id)
                    if elem:
                        if isinstance(elem, System):
                            lines.append(f'  System({elem.id}, "{elem.name}", "{elem.description}")')
                lines.append("}")
        
        # Add legend if enabled
        if self.plantuml_config.get('show_legend', True):
            lines.extend([
                "",
                "SHOW_LEGEND()"
            ])
        
        lines.append("@enduml")
        
        return '\n'.join(lines)
    
    def _render_container_diagram(self, model: C4Model) -> str:
        """Render Container Level diagram"""
        lines = [
            "@startuml",
            "!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Container.puml",
            "",
            "title Container Diagram",
            ""
        ]
        
        # Add theme if specified
        theme = self.plantuml_config.get('theme')
        if theme:
            lines.append(f"!theme {theme}")
            lines.append("")
        
        # Group elements by system/boundary
        boundaries = {}
        no_boundary = []
        
        for element in model.elements.values():
            # Find which boundary this element belongs to
            in_boundary = False
            for boundary_name, element_ids in model.boundaries.items():
                if element.id in element_ids:
                    if boundary_name not in boundaries:
                        boundaries[boundary_name] = []
                    boundaries[boundary_name].append(element)
                    in_boundary = True
                    break
            
            if not in_boundary:
                no_boundary.append(element)
        
        # Render elements with boundaries
        for boundary_name, elements in boundaries.items():
            boundary_id = boundary_name.lower().replace(" ", "_").replace("-", "_")
            lines.append(f'System_Boundary({boundary_id}, "{boundary_name}") {{')
            
            for element in elements:
                if isinstance(element, Container):
                    tech = self._format_technology(element.technology)
                    lines.append(f'  Container({element.id}, "{element.name}", "{tech}", "{element.description}")')
                elif isinstance(element, Database):
                    tech = self._format_technology(element.technology)
                    lines.append(f'  ContainerDb({element.id}, "{element.name}", "{tech}", "{element.description}")')
                elif isinstance(element, System):
                    lines.append(f'  System({element.id}, "{element.name}", "{element.description}")')
            
            lines.append("}")
            lines.append("")
        
        # Render elements without boundaries
        for element in no_boundary:
            if isinstance(element, Container):
                tech = self._format_technology(element.technology)
                lines.append(f'Container({element.id}, "{element.name}", "{tech}", "{element.description}")')
            elif isinstance(element, Database):
                tech = self._format_technology(element.technology)
                lines.append(f'ContainerDb({element.id}, "{element.name}", "{tech}", "{element.description}")')
            elif isinstance(element, ExternalSystem):
                lines.append(f'System_Ext({element.id}, "{element.name}", "{element.description}")')
        
        lines.append("")
        
        # Add relationships
        for relationship in model.relationships:
            lines.append(f'Rel({relationship.source_id}, {relationship.target_id}, '
                        f'"{relationship.description}", "{relationship.protocol}")')
        
        # Add legend if enabled
        if self.plantuml_config.get('show_legend', True):
            lines.extend([
                "",
                "SHOW_LEGEND()"
            ])
        
        lines.append("@enduml")
        
        return '\n'.join(lines)
    
    def _render_component_diagram(self, model: C4Model) -> str:
        """Render Component Level diagram"""
        lines = [
            "@startuml",
            "!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Component.puml",
            "",
            "title Component Diagram",
            ""
        ]
        
        # Add theme if specified
        theme = self.plantuml_config.get('theme')
        if theme:
            lines.append(f"!theme {theme}")
            lines.append("")
        
        # Group elements by container
        containers = {}
        
        for element in model.elements.values():
            if isinstance(element, Container):
                containers[element.id] = {
                    "container": element,
                    "components": []
                }
            elif isinstance(element, Component):
                container_id = element.container_id
                if container_id not in containers:
                    containers[container_id] = {"components": []}
                containers[container_id]["components"].append(element)
        
        # Render containers with their components
        for container_id, data in containers.items():
            container = data.get("container")
            components = data.get("components", [])
            
            if container:
                container_tech = self._format_technology(container.technology)
                lines.append(f'Container({container_id}, "{container.name}", "{container_tech}", "{container.description}") {{')
            else:
                # Create a placeholder container
                lines.append(f'Container({container_id}, "Unknown Container", "", "") {{')
            
            for component in components:
                tech = self._format_technology(component.technology)
                lines.append(f'  Component({component.id}, "{component.name}", "{tech}", "{component.description}")')
            
            lines.append("}")
            lines.append("")
        
        # Add databases and external systems
        for element in model.elements.values():
            if isinstance(element, Database):
                tech = self._format_technology(element.technology)
                lines.append(f'ContainerDb({element.id}, "{element.name}", "{tech}", "{element.description}")')
            elif isinstance(element, ExternalSystem):
                lines.append(f'System_Ext({element.id}, "{element.name}", "{element.description}")')
        
        lines.append("")
        
        # Add relationships
        for relationship in model.relationships:
            lines.append(f'Rel({relationship.source_id}, {relationship.target_id}, '
                        f'"{relationship.description}", "{relationship.protocol}")')
        
        # Add legend if enabled
        if self.plantuml_config.get('show_legend', True):
            lines.extend([
                "",
                "SHOW_LEGEND()"
            ])
        
        lines.append("@enduml")
        
        return '\n'.join(lines)
    
    def _render_code_diagram(self, model: C4Model) -> str:
        """Render Code Level diagram"""
        lines = [
            "@startuml",
            "title Code/Class Diagram",
            ""
        ]
        
        # Add theme if specified
        theme = self.plantuml_config.get('theme')
        if theme:
            lines.append(f"!theme {theme}")
            lines.append("")
        
        # Group by package/module
        if model.boundaries:
            for package, element_ids in model.boundaries.items():
                lines.append(f'package "{package}" {{')
                
                for elem_id in element_ids:
                    elem = model.get_element(elem_id)
                    if elem and isinstance(elem, Component):
                        metadata = elem.metadata
                        comp_type = metadata.get("type", "class")
                        
                        # Create class/interface definition
                        lines.append(f'  {comp_type} "{elem.name}" as {elem.id} {{')
                        
                        # Add methods if available
                        methods = metadata.get("methods", [])
                        for method in methods[:5]:  # Limit to 5 methods
                            method_name = method.get("name", "")
                            lines.append(f'    + {method_name}()')
                        
                        if len(methods) > 5:
                            lines.append(f'    + ... ({len(methods) - 5} more)')
                        
                        lines.append("  }")
                
                lines.append("}")
                lines.append("")
        
        # Add relationships
        for relationship in model.relationships:
            rel_type = "-->"
            if relationship.protocol == "inheritance":
                rel_type = "--|>"
            elif relationship.protocol == "implements":
                rel_type = "..|>"
            elif relationship.protocol == "association":
                rel_type = "-->"
            
            lines.append(f'{relationship.source_id} {rel_type} {relationship.target_id} : "{relationship.description}"')
        
        lines.append("@enduml")
        
        return '\n'.join(lines)
    
    def _render_generic_diagram(self, model: C4Model) -> str:
        """Render generic diagram for unknown level"""
        lines = [
            "@startuml",
            "!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Container.puml",
            "",
            "title Architecture Diagram",
            ""
        ]
        
        # Add all elements
        for element in model.elements.values():
            if isinstance(element, Person):
                lines.append(f'Person({element.id}, "{element.name}", "{element.description}")')
            elif isinstance(element, System):
                lines.append(f'System({element.id}, "{element.name}", "{element.description}")')
            elif isinstance(element, Container):
                tech = self._format_technology(element.technology)
                lines.append(f'Container({element.id}, "{element.name}", "{tech}", "{element.description}")')
            elif isinstance(element, Component):
                tech = self._format_technology(element.technology)
                lines.append(f'Component({element.id}, "{element.name}", "{tech}", "{element.description}")')
            elif isinstance(element, Database):
                tech = self._format_technology(element.technology)
                lines.append(f'ContainerDb({element.id}, "{element.name}", "{tech}", "{element.description}")')
            elif isinstance(element, ExternalSystem):
                lines.append(f'System_Ext({element.id}, "{element.name}", "{element.description}")')
        
        lines.append("")
        
        # Add relationships
        for relationship in model.relationships:
            lines.append(f'Rel({relationship.source_id}, {relationship.target_id}, '
                        f'"{relationship.description}", "{relationship.protocol}")')
        
        lines.append("@enduml")
        
        return '\n'.join(lines)
    
    def _format_technology(self, technology_list: List[str]) -> str:
        """Format technology list for PlantUML"""
        if not technology_list:
            return ""
        
        # Join technologies, limit to 2 for readability
        tech_display = technology_list[:2]
        return ", ".join(tech_display)