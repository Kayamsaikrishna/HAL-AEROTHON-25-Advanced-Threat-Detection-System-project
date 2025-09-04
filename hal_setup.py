#!/usr/bin/env python3
"""
HAL AEROTHON'25 - Advanced Threat Detection System
Setup script for installation and deployment
"""

from setuptools import setup, find_packages
import os

# Read the contents of README file
this_directory = os.path.abspath(os.path.dirname(__file__))
with open(os.path.join(this_directory, 'README.md'), encoding='utf-8') as f:
    long_description = f.read()

# Read requirements
def read_requirements():
    with open('requirements.txt', 'r') as file:
        return [line.strip() for line in file if line.strip() and not line.startswith('#')]

setup(
    name="hal-aerothon-threat-detection",
    version="2.0.0",
    author="HAL AEROTHON'25 Team",
    author_email="team@hal-aerothon.com",
    description="Advanced AI-powered threat detection and surveillance system",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/HAL_AEROTHON_PROJECT",
    project_urls={
        "Bug Tracker": "https://github.com/yourusername/HAL_AEROTHON_PROJECT/issues",
        "Documentation": "https://github.com/yourusername/HAL_AEROTHON_PROJECT/docs",
        "Source Code": "https://github.com/yourusername/HAL_AEROTHON_PROJECT",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Multimedia :: Video :: Capture",
        "Topic :: Security",
        "Topic :: System :: Monitoring",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.7.0",
            "isort>=5.12.0",
            "mypy>=1.5.0",
            "sphinx>=7.1.0",
            "sphinx-rtd-theme>=1.3.0",
        ],
        "performance": [
            "memory-profiler>=0.60.0",
            "line-profiler>=4.0.0",
            "psutil>=5.9.0",
            "GPUtil>=1.4.0",
        ],
        "visualization": [
            "plotly-dash>=2.14.1",
            "matplotlib>=3.7.1",
            "seaborn>=0.12.2",
        ],
        "api": [
            "flask>=2.3.2",
            "fastapi>=0.100.0",
            "uvicorn>=0.23.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "hal-threat-detection=app3:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.yaml", "*.json", "*.md"],
    },
    zip_safe=False,
    keywords=[
        "computer-vision", "object-detection", "surveillance", "security", 
        "yolo", "ai", "machine-learning", "threat-detection", "tracking",
        "opencv", "real-time", "intelligence", "monitoring"
    ],
)