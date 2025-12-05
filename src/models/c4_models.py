from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

class C4Level(Enum):
    CONTEXT = "context"
    CONTAINER = "container"
    COMPONENT = "component"
    CODE = "code"

class ElementType(Enum):
    PERSON = "person"
    SYSTEM = "system"
    CONTAINER = "container"
    COMPONENT = "component"
    DATABASE = "database"
    QUEUE = "queue"
    EXTERNAL = "external"

class Technology(Enum):
    JAVA = "Java"
    PYTHON = "Python"
    NODEJS = "Node.js"
    GO = "Go"
    POSTGRESQL = "PostgreSQL"
    MYSQL = "MySQL"
    MONGO_DB = "MongoDB"
    REDIS = "Redis"
    KAFKA = "Kafka"
    NGINX = "Nginx"
    DOCKER = "Docker"
    KUBERNETES = "Kubernetes"
    AWS = "AWS"
    AZURE = "Azure"
    GCP = "Google Cloud"

@dataclass
class C4Element:
    """Base class for C4 model elements"""
    id: str
    name: str
    description: str = ""
    technology: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "technology": self.technology,
            "tags": self.tags,
            "metadata": self.metadata
        }

@dataclass
class Person(C4Element):
    """Person in C4 model"""
    role: str = ""
    
    def to_dict(self):
        base_dict = super().to_dict()
        base_dict.update({"role": self.role, "type": "person"})
        return base_dict

@dataclass
class System(C4Element):
    """System in C4 model"""
    containers: List['Container'] = field(default_factory=list)
    
    def to_dict(self):
        base_dict = super().to_dict()
        base_dict.update({
            "type": "system",
            "containers": [c.to_dict() for c in self.containers]
        })
        return base_dict

@dataclass
class Container(C4Element):
    """Container in C4 model"""
    system_id: str = ""
    components: List['Component'] = field(default_factory=list)
    ports: List[int] = field(default_factory=list)
    protocol: str = "HTTP"
    
    def to_dict(self):
        base_dict = super().to_dict()
        base_dict.update({
            "type": "container",
            "system_id": self.system_id,
            "components": [c.to_dict() for c in self.components],
            "ports": self.ports,
            "protocol": self.protocol
        })
        return base_dict

@dataclass
class Component(C4Element):
    """Component in C4 model"""
    container_id: str = ""
    language: str = ""
    
    def to_dict(self):
        base_dict = super().to_dict()
        base_dict.update({
            "type": "component",
            "container_id": self.container_id,
            "language": self.language
        })
        return base_dict

@dataclass
class Database(C4Element):
    """Database in C4 model"""
    container_id: str = ""
    schema: str = ""
    
    def to_dict(self):
        base_dict = super().to_dict()
        base_dict.update({
            "type": "database",
            "container_id": self.container_id,
            "schema": self.schema
        })
        return base_dict

@dataclass
class ExternalSystem(C4Element):
    """External system in C4 model"""
    api_type: str = ""
    
    def to_dict(self):
        base_dict = super().to_dict()
        base_dict.update({
            "type": "external",
            "api_type": self.api_type
        })
        return base_dict

@dataclass
class Relationship:
    """Relationship between C4 elements"""
    source_id: str
    target_id: str
    description: str = ""
    protocol: str = ""
    technology: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self):
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "description": self.description,
            "protocol": self.protocol,
            "technology": self.technology,
            "metadata": self.metadata
        }

@dataclass
class C4Model:
    """Complete C4 model for a specific level"""
    level: C4Level
    elements: Dict[str, C4Element] = field(default_factory=dict)
    relationships: List[Relationship] = field(default_factory=list)
    boundaries: Dict[str, List[str]] = field(default_factory=dict)
    
    def add_element(self, element: C4Element):
        self.elements[element.id] = element
    
    def add_relationship(self, relationship: Relationship):
        self.relationships.append(relationship)
    
    def add_to_boundary(self, boundary_name: str, element_id: str):
        if boundary_name not in self.boundaries:
            self.boundaries[boundary_name] = []
        self.boundaries[boundary_name].append(element_id)
    
    def get_element(self, element_id: str) -> Optional[C4Element]:
        return self.elements.get(element_id)
    
    def get_relationships_for(self, element_id: str) -> List[Relationship]:
        return [r for r in self.relationships 
                if r.source_id == element_id or r.target_id == element_id]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "level": self.level.value,
            "elements": {k: v.to_dict() for k, v in self.elements.items()},
            "relationships": [r.to_dict() for r in self.relationships],
            "boundaries": self.boundaries
        }