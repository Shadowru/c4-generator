from typing import Dict, List, Any, Optional
from ..models.c4_models import *
import logging

logger = logging.getLogger(__name__)

class MermaidRenderer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.mermaid_config = config.get('output', {}).get('mermaid', {})
        
    def render(self, model: C4Model, level: str = "container") -> str:
        """Render C4 model as Mermaid diagram"""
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
        """Render Context Level diagram in Mermaid"""
        lines = [
            "---",
            "title: System Context Diagram",
            "---",
            "flowchart TD"
        ]
        
        # Add subgraphs for boundaries
        boundaries = model.boundaries.copy()
        elements_in_boundaries = set()
        
        for boundary_name, element_ids in boundaries.items():
            boundary_id = self._sanitize_id(boundary_name)
            lines.append(f"    subgraph {boundary_id}[\"{boundary_name}\"]")
            
            for elem_id in element_ids:
                elem = model.get_element(elem_id)
                if elem:
                    elem_mermaid = self._element_to_mermaid(elem)
                    lines.append(f"        {elem_mermaid}")
                    elements_in_boundaries.add(elem_id)
            
            lines.append("    end")
        
        # Add elements not in boundaries
        for element in model.elements.values():
            if element.id not in elements_in_boundaries:
                elem_mermaid = self._element_to_mermaid(element)
                lines.append(f"    {elem_mermaid}")
        
        # Add relationships
        lines.append("")
        lines.append("    %% Relationships")
        for relationship in model.relationships:
            source_id = self._sanitize_id(relationship.source_id)
            target_id = self._sanitize_id(relationship.target_id)
            
            arrow = "-->"
            if relationship.protocol:
                arrow = f"-. \"{relationship.protocol}\" .->"
            
            lines.append(f"    {source_id} {arrow} {target_id}")
        
        return '\n'.join(lines)
    
    def _render_container_diagram(self, model: C4Model) -> str:
        """Render Container Level diagram in Mermaid"""
        lines = [
            "---",
            "title: Container Diagram",
            f"direction: {self.mermaid_config.get('direction', 'TB')}",
            "---",
            "flowchart TD"
        ]
        
        # Group elements by type for styling
        containers = []
        databases = []
        external_systems = []
        
        for element in model.elements.values():
            if isinstance(element, Container):
                containers.append(element)
            elif isinstance(element, Database):
                databases.append(element)
            elif isinstance(element, ExternalSystem):
                external_systems.append(element)
        
        # Define styles
        lines.append("")
        lines.append("    %% Styles")
        lines.append('    classDef container fill:#e1f5fe,stroke:#01579b,stroke-width:2px')
        lines.append('    classDef database fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px')
        lines.append('    classDef external fill:#fce4ec,stroke:#880e4f,stroke-width:2px')
        lines.append('    classDef queue fill:#fff3e0,stroke:#e65100,stroke-width:2px')
        lines.append('    classDef person fill:#f3e5f5,stroke:#4a148c,stroke-width:2px')
        
        # Add containers
        lines.append("")
        lines.append("    %% Containers")
        for container in containers:
            container_id = self._sanitize_id(container.id)
            tech = self._format_technology(container.technology)
            label = f"{container.name}\\n({tech})" if tech else container.name
            
            # Choose shape based on container type
            shape = "container"
            if any(db in tech.lower() for db in ['postgresql', 'mysql', 'mongodb', 'redis']):
                shape = "database"
                lines.append(f'    {container_id}["{label}"]')
                lines.append(f'    class {container_id} database')
            else:
                lines.append(f'    {container_id}["{label}"]')
                lines.append(f'    class {container_id} container')
        
        # Add databases
        lines.append("")
        lines.append("    %% Databases")
        for database in databases:
            db_id = self._sanitize_id(database.id)
            tech = self._format_technology(database.technology)
            label = f"{database.name}\\n({tech})" if tech else database.name
            
            lines.append(f'    {db_id}["{label}"]')
            lines.append(f'    class {db_id} database')
        
        # Add external systems
        lines.append("")
        lines.append("    %% External Systems")
        for external in external_systems:
            ext_id = self._sanitize_id(external.id)
            label = f"{external.name}\\n({external.api_type})"
            
            lines.append(f'    {ext_id}["{label}"]')
            lines.append(f'    class {ext_id} external')
        
        # Add relationships
        lines.append("")
        lines.append("    %% Relationships")
        for relationship in model.relationships:
            source_id = self._sanitize_id(relationship.source_id)
            target_id = self._sanitize_id(relationship.target_id)
            
            # Customize arrow based on protocol
            if relationship.protocol.lower() in ['http', 'https', 'rest']:
                arrow_style = "---"
                arrow_text = f"|{relationship.description}|"
            elif relationship.protocol.lower() in ['grpc', 'thrift']:
                arrow_style = "-.->"
                arrow_text = f"|{relationship.protocol}|"
            elif relationship.protocol.lower() in ['kafka', 'rabbitmq', 'message']:
                arrow_style = "==>"
                arrow_text = f"|Message|"
            else:
                arrow_style = "-->"
                arrow_text = f"|{relationship.description or relationship.protocol}|"
            
            lines.append(f'    {source_id} {arrow_style}{arrow_text}{target_id}')
        
        return '\n'.join(lines)
    
    def _render_component_diagram(self, model: C4Model) -> str:
        """Render Component Level diagram in Mermaid"""
        lines = [
            "---",
            "title: Component Diagram",
            "---",
            "flowchart TD"
        ]
        
        # Group components by container
        container_map = {}
        for element in model.elements.values():
            if isinstance(element, Component):
                container_id = element.container_id
                if container_id not in container_map:
                    container_map[container_id] = []
                container_map[container_id].append(element)
            elif isinstance(element, Container):
                # Also add containers themselves
                if element.id not in container_map:
                    container_map[element.id] = []
        
        # Define styles
        lines.append("")
        lines.append("    %% Styles")
        lines.append('    classDef service fill:#e8f5e8,stroke:#2e7d32')
        lines.append('    classDef controller fill:#fff3e0,stroke:#f57c00')
        lines.append('    classDef repository fill:#f3e5f5,stroke:#7b1fa2')
        lines.append('    classDef entity fill:#e3f2fd,stroke:#1565c0')
        
        # Create subgraphs for containers
        for container_id, components in container_map.items():
            container = model.get_element(container_id)
            container_name = container.name if container else container_id
            
            lines.append(f"    subgraph {self._sanitize_id(container_id)}[\"{container_name}\"]")
            lines.append('        direction TB')
            
            for component in components:
                if isinstance(component, Component):
                    comp_id = self._sanitize_id(component.id)
                    label = f"{component.name}\\n({component.language})"
                    
                    # Determine component type for styling
                    comp_type = "service"
                    if "controller" in component.name.lower():
                        comp_type = "controller"
                    elif "repository" in component.name.lower():
                        comp_type = "repository"
                    elif "entity" in component.name.lower():
                        comp_type = "entity"
                    
                    lines.append(f'        {comp_id}["{label}"]')
                    lines.append(f'        class {comp_id} {comp_type}')
            
            lines.append("    end")
        
        # Add relationships
        lines.append("")
        lines.append("    %% Relationships")
        for relationship in model.relationships:
            source_id = self._sanitize_id(relationship.source_id)
            target_id = self._sanitize_id(relationship.target_id)
            
            lines.append(f'    {source_id} -->|"{relationship.description}"| {target_id}')
        
        return '\n'.join(lines)
    
    def _render_code_diagram(self, model: C4Model) -> str:
        """Render Code Level diagram in Mermaid"""
        lines = [
            "---",
            "title: Code/Class Diagram",
            "---",
            "classDiagram"
        ]
        
        # Group by package/module
        if model.boundaries:
            for package, element_ids in model.boundaries.items():
                lines.append(f"    namespace {package} {{")
                
                for elem_id in element_ids:
                    elem = model.get_element(elem_id)
                    if elem and isinstance(elem, Component):
                        metadata = elem.metadata
                        comp_type = metadata.get("type", "class")
                        
                        # Create class definition
                        lines.append(f"        class {elem.name} {{")
                        
                        # Add methods if available
                        methods = metadata.get("methods", [])
                        for method in methods[:3]:  # Limit to 3 methods for readability
                            method_name = method.get("name", "")
                            lines.append(f"            +{method_name}()")
                        
                        if len(methods) > 3:
                            lines.append(f"            ...")
                        
                        lines.append(f"        }}")
                
                lines.append("    }")
        
        # Add relationships
        lines.append("")
        for relationship in model.relationships:
            source_elem = model.get_element(relationship.source_id)
            target_elem = model.get_element(relationship.target_id)
            
            if source_elem and target_elem:
                source_name = source_elem.name
                target_name = target_elem.name
                
                rel_symbol = "-->"
                if relationship.protocol == "inheritance":
                    rel_symbol = "--|>"
                elif relationship.protocol == "implements":
                    rel_symbol = "..|>"
                elif relationship.protocol == "association":
                    rel_symbol = "-->"
                
                lines.append(f"    {source_name} {rel_symbol} {target_name} : {relationship.description}")
        
        return '\n'.join(lines)
    
    def _render_generic_diagram(self, model: C4Model) -> str:
        """Render generic diagram for unknown level"""
        lines = [
            "---",
            "title: Architecture Diagram",
            "---",
            "flowchart TD"
        ]
        
        # Add all elements
        for element in model.elements.values():
            elem_id = self._sanitize_id(element.id)
            
            if isinstance(element, Person):
                lines.append(f'    {elem_id}["👤 {element.name}"]')
                lines.append(f'    class {elem_id} person')
            elif isinstance(element, System):
                lines.append(f'    {elem_id}["🏢 {element.name}"]')
                lines.append(f'    class {elem_id} system')
            elif isinstance(element, Container):
                tech = self._format_technology(element.technology)
                label = f"📦 {element.name}\\n({tech})" if tech else f"📦 {element.name}"
                lines.append(f'    {elem_id}["{label}"]')
                lines.append(f'    class {elem_id} container')
            elif isinstance(element, Component):
                label = f"⚙️ {element.name}\\n({element.language})"
                lines.append(f'    {elem_id}["{label}"]')
                lines.append(f'    class {elem_id} component')
            elif isinstance(element, Database):
                tech = self._format_technology(element.technology)
                label = f"💾 {element.name}\\n({tech})" if tech else f"💾 {element.name}"
                lines.append(f'    {elem_id}["{label}"]')
                lines.append(f'    class {elem_id} database')
            elif isinstance(element, ExternalSystem):
                label = f"🌐 {element.name}\\n({element.api_type})"
                lines.append(f'    {elem_id}["{label}"]')
                lines.append(f'    class {elem_id} external')
        
        # Define styles
        lines.append("")
        lines.append("    %% Styles")
        lines.append('    classDef person fill:#f3e5f5,stroke:#4a148c')
        lines.append('    classDef system fill:#e1f5fe,stroke:#01579b')
        lines.append('    classDef container fill:#e8f5e8,stroke:#2e7d32')
        lines.append('    classDef component fill:#fff3e0,stroke:#f57c00')
        lines.append('    classDef database fill:#fce4ec,stroke:#880e4f')
        lines.append('    classDef external fill:#fff3e0,stroke:#ff6f00')
        
        # Add relationships
        lines.append("")
        for relationship in model.relationships:
            source_id = self._sanitize_id(relationship.source_id)
            target_id = self._sanitize_id(relationship.target_id)
            
            lines.append(f'    {source_id} -->|"{relationship.description}"| {target_id}')
        
        return '\n'.join(lines)
    
    def _element_to_mermaid(self, element: C4Element) -> str:
        """Convert C4 element to Mermaid syntax"""
        elem_id = self._sanitize_id(element.id)
        
        if isinstance(element, Person):
            return f'{elem_id}["👤 {element.name}"]'
        elif isinstance(element, System):
            return f'{elem_id}["🏢 {element.name}"]'
        elif isinstance(element, Container):
            tech = self._format_technology(element.technology)
            label = f"📦 {element.name}\\n({tech})" if tech else f"📦 {element.name}"
            return f'{elem_id}["{label}"]'
        elif isinstance(element, Component):
            label = f"⚙️ {element.name}\\n({element.language})"
            return f'{elem_id}["{label}"]'
        elif isinstance(element, Database):
            tech = self._format_technology(element.technology)
            label = f"💾 {element.name}\\n({tech})" if tech else f"💾 {element.name}"
            return f'{elem_id}["{label}"]'
        elif isinstance(element, ExternalSystem):
            label = f"🌐 {element.name}\\n({element.api_type})"
            return f'{elem_id}["{label}"]'
        else:
            return f'{elem_id}["{element.name}"]'
    
    def _sanitize_id(self, identifier: str) -> str:
        """Sanitize identifier for Mermaid syntax"""
        # Replace special characters with underscores
        sanitized = identifier.replace('.', '_').replace('-', '_').replace(' ', '_')
        # Remove any remaining non-alphanumeric characters except underscores
        import re
        sanitized = re.sub(r'[^A-Za-z0-9_]', '', sanitized)
        return sanitized
    
    def _format_technology(self, technology_list: List[str]) -> str:
        """Format technology list for display"""
        if not technology_list:
            return ""
        
        # Join technologies, limit to 2 for readability
        tech_display = technology_list[:2]
        return ", ".join(tech_display)
    
    def render_interactive_html(self, model: C4Model, level: str = "container") -> str:
        """Render interactive HTML with Mermaid diagram"""
        mermaid_code = self.render(model, level)
        
        html_template = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>C4 Diagram - {level.capitalize()} Level</title>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f5f5;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 20px;
        }}
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 2px solid #e0e0e0;
        }}
        .controls {{
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }}
        .controls button {{
            padding: 8px 16px;
            background: #4CAF50;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
        }}
        .controls button:hover {{
            background: #45a049;
        }}
        .diagram-container {{
            width: 100%;
            min-height: 600px;
            border: 1px solid #ddd;
            border-radius: 4px;
            overflow: auto;
            background: white;
        }}
        .info-panel {{
            margin-top: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 4px;
            border-left: 4px solid #4CAF50;
        }}
        .legend {{
            display: flex;
            flex-wrap: wrap;
            gap: 15px;
            margin-top: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 4px;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .legend-color {{
            width: 20px;
            height: 20px;
            border-radius: 3px;
        }}
        .element-list {{
            margin-top: 20px;
        }}
        .element-list h3 {{
            margin-bottom: 10px;
            color: #333;
        }}
        .element-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 10px;
        }}
        .element-card {{
            padding: 10px;
            background: #f8f9fa;
            border-radius: 4px;
            border: 1px solid #e0e0e0;
            font-size: 14px;
        }}
        .element-card strong {{
            display: block;
            margin-bottom: 5px;
            color: #2c3e50;
        }}
        .element-type {{
            font-size: 12px;
            color: #7f8c8d;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        pre {{
            background: #2d2d2d;
            color: #f8f8f2;
            padding: 15px;
            border-radius: 4px;
            overflow-x: auto;
            font-size: 13px;
            margin-top: 20px;
        }}
        .tab-container {{
            margin-top: 20px;
        }}
        .tab-buttons {{
            display: flex;
            border-bottom: 1px solid #ddd;
        }}
        .tab-button {{
            padding: 10px 20px;
            background: none;
            border: none;
            cursor: pointer;
            font-size: 14px;
            border-bottom: 2px solid transparent;
        }}
        .tab-button.active {{
            border-bottom: 2px solid #4CAF50;
            color: #4CAF50;
            font-weight: bold;
        }}
        .tab-content {{
            padding: 20px 0;
        }}
        .tab-pane {{
            display: none;
        }}
        .tab-pane.active {{
            display: block;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>C4 Diagram: {level.capitalize()} Level</h1>
            <div>
                <small>Generated: <span id="generated-date">{self._get_current_date()}</span></small>
            </div>
        </div>
        
        <div class="controls">
            <button onclick="zoomIn()">Zoom In</button>
            <button onclick="zoomOut()">Zoom Out</button>
            <button onclick="resetZoom()">Reset Zoom</button>
            <button onclick="downloadDiagram()">Download PNG</button>
            <button onclick="toggleTheme()">Toggle Theme</button>
        </div>
        
        <div class="diagram-container" id="diagram">
            <!-- Diagram will be rendered here by Mermaid -->
        </div>
        
        <div class="tab-container">
            <div class="tab-buttons">
                <button class="tab-button active" onclick="showTab('info')">Information</button>
                <button class="tab-button" onclick="showTab('elements')">Elements</button>
                <button class="tab-button" onclick="showTab('relationships')">Relationships</button>
                <button class="tab-button" onclick="showTab('code')">Mermaid Code</button>
            </div>
            
            <div class="tab-content">
                <div id="info-tab" class="tab-pane active">
                    <div class="info-panel">
                        <h3>Diagram Information</h3>
                        <p>This diagram shows the {level} level architecture with {len(model.elements)} elements and {len(model.relationships)} relationships.</p>
                        <p><strong>Level:</strong> {level.capitalize()}</p>
                        <p><strong>Elements:</strong> {len(model.elements)}</p>
                        <p><strong>Relationships:</strong> {len(model.relationships)}</p>
                    </div>
                    
                    <div class="legend">
                        <div class="legend-item">
                            <div class="legend-color" style="background: #e1f5fe;"></div>
                            <span>Container/System</span>
                        </div>
                        <div class="legend-item">
                            <div class="legend-color" style="background: #e8f5e8;"></div>
                            <span>Database</span>
                        </div>
                        <div class="legend-item">
                            <div class="legend-color" style="background: #fce4ec;"></div>
                            <span>External System</span>
                        </div>
                        <div class="legend-item">
                            <div class="legend-color" style="background: #fff3e0;"></div>
                            <span>Queue/Message</span>
                        </div>
                        <div class="legend-item">
                            <div class="legend-color" style="background: #f3e5f5;"></div>
                            <span>Person/User</span>
                        </div>
                    </div>
                </div>
                
                <div id="elements-tab" class="tab-pane">
                    <div class="element-list">
                        <h3>Elements ({len(model.elements)})</h3>
                        <div class="element-grid">
                            {"".join(self._generate_element_cards(model))}
                        </div>
                    </div>
                </div>
                
                <div id="relationships-tab" class="tab-pane">
                    <div class="element-list">
                        <h3>Relationships ({len(model.relationships)})</h3>
                        <div class="element-grid">
                            {"".join(self._generate_relationship_cards(model))}
                        </div>
                    </div>
                </div>
                
                <div id="code-tab" class="tab-pane">
                    <h3>Mermaid Diagram Code</h3>
                    <pre id="mermaid-code">{mermaid_code}</pre>
                    <button onclick="copyCode()" style="margin-top: 10px;">Copy Code</button>
                </div>
            </div>
        </div>
    </div>

    <script>
        mermaid.initialize({{
            startOnLoad: true,
            theme: 'default',
            flowchart: {{
                useMaxWidth: true,
                htmlLabels: true
            }},
            securityLevel: 'loose'
        }});
        
        let currentZoom = 1;
        let isDarkTheme = false;
        
        // Initialize diagram
        document.addEventListener('DOMContentLoaded', function() {{
            renderDiagram();
        }});
        
        function renderDiagram() {{
            const diagramDiv = document.getElementById('diagram');
            diagramDiv.innerHTML = `<div class="mermaid">\\n{mermaid_code}\\n</div>`;
            mermaid.init(undefined, diagramDiv.querySelectorAll('.mermaid'));
        }}
        
        function zoomIn() {{
            currentZoom += 0.1;
            updateZoom();
        }}
        
        function zoomOut() {{
            currentZoom = Math.max(0.5, currentZoom - 0.1);
            updateZoom();
        }}
        
        function resetZoom() {{
            currentZoom = 1;
            updateZoom();
        }}
        
        function updateZoom() {{
            const diagram = document.querySelector('#diagram svg');
            if (diagram) {{
                diagram.style.transform = `scale(${{currentZoom}})`;
                diagram.style.transformOrigin = 'top left';
            }}
        }}
        
        function toggleTheme() {{
            isDarkTheme = !isDarkTheme;
            document.body.style.backgroundColor = isDarkTheme ? '#2d2d2d' : '#f5f5f5';
            document.querySelector('.container').style.backgroundColor = isDarkTheme ? '#3d3d3d' : 'white';
            document.querySelector('.container').style.color = isDarkTheme ? '#ffffff' : 'inherit';
        }}
        
        function downloadDiagram() {{
            const svg = document.querySelector('#diagram svg');
            if (!svg) {{
                alert('No diagram to download');
                return;
            }}
            
            const serializer = new XMLSerializer();
            const source = serializer.serializeToString(svg);
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            const img = new Image();
            
            img.onload = function() {{
                canvas.width = img.width;
                canvas.height = img.height;
                ctx.drawImage(img, 0, 0);
                
                const a = document.createElement('a');
                a.download = 'c4-diagram-{level}.png';
                a.href = canvas.toDataURL('image/png');
                a.click();
            }};
            
            img.src = 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(source)));
        }}
        
        function showTab(tabName) {{
            // Update tab buttons
            document.querySelectorAll('.tab-button').forEach(button => {{
                button.classList.remove('active');
                if (button.textContent.toLowerCase().includes(tabName)) {{
                    button.classList.add('active');
                }}
            }});
            
            // Update tab content
            document.querySelectorAll('.tab-pane').forEach(pane => {{
                pane.classList.remove('active');
            }});
            document.getElementById(tabName + '-tab').classList.add('active');
        }}
        
        function copyCode() {{
            const codeElement = document.getElementById('mermaid-code');
            const textArea = document.createElement('textarea');
            textArea.value = codeElement.textContent;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            
            alert('Code copied to clipboard!');
        }}
    </script>
</body>
</html>'''
        
        return html_template
    
    def _get_current_date(self) -> str:
        """Get current date string"""
        from datetime import datetime
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    def _generate_element_cards(self, model: C4Model) -> List[str]:
        """Generate HTML cards for elements"""
        cards = []
        for element in model.elements.values():
            element_type = element.__class__.__name__
            tech = self._format_technology(getattr(element, 'technology', []))
            
            card = f'''
            <div class="element-card">
                <strong>{element.name}</strong>
                <div class="element-type">{element_type}</div>
                <div>{element.description[:50]}{'...' if len(element.description) > 50 else ''}</div>
                {f'<div><small>Tech: {tech}</small></div>' if tech else ''}
            </div>
            '''
            cards.append(card)
        return cards
    
    def _generate_relationship_cards(self, model: C4Model) -> List[str]:
        """Generate HTML cards for relationships"""
        cards = []
        for rel in model.relationships:
            source = model.get_element(rel.source_id)
            target = model.get_element(rel.target_id)
            
            source_name = source.name if source else rel.source_id
            target_name = target.name if target else rel.target_id
            
            card = f'''
            <div class="element-card">
                <strong>{source_name} → {target_name}</strong>
                <div>{rel.description}</div>
                <div><small>Protocol: {rel.protocol}</small></div>
            </div>
            '''
            cards.append(card)
        return cards