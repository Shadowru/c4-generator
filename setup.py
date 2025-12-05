from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="c4-diagram-generator",
    version="1.0.0",
    author="C4 Diagram Generator",
    author_email="example@example.com",
    description="Generate C4 diagrams from code, Docker and Terraform configurations",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/c4-diagram-generator",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Documentation",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "PyYAML>=6.0",
        "networkx>=3.0",
        "pydantic>=2.0",
        "Jinja2>=3.0",
        "fastapi>=0.100.0",
        "uvicorn>=0.23.0",
        "watchdog>=3.0.0",
        "graphviz>=0.20.0",
        "docker>=6.0.0",
        "chardet>=5.0.0",
        "hcl2>=0.3.0",
    ],
    entry_points={
        "console_scripts": [
            "c4-generator=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["config/*.yaml", "templates/*.html"],
    },
)