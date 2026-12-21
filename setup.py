"""
Tactics RPG Game — Setup Configuration

Build/installation metadata for setuptools.
"""

from setuptools import setup, find_packages

setup(
    name="tactics-rpg",
    version="1.0.0",
    description="A turn-based tactics game with narrative campaigns, class promotions, and elemental magic",
    author="Game Developer",
    license="MIT",  # Adjust to your chosen license
    
    # Python version requirement (3.10+ for PEP 604 union syntax)
    python_requires=">=3.10",
    
    # Package discovery (finds 'python' directory; adjust if needed)
    packages=find_packages(),
    
    # Dependencies
    install_requires=[
        "pygame>=2.1.0",
    ],
    
    # Optional development dependencies
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "mypy>=1.0.0",
            "black>=23.0.0",
        ],
    },
    
    # Entry point (main game executable)
    # Uncomment once you have a main.py that can be called directly:
    # entry_points={
    #     "console_scripts": [
    #         "tactics-rpg=main:main",
    #     ],
    # },
    
    # Project URLs
    project_urls={
        "Repository": "https://github.com/yourusername/tactics-rpg",
        "Bug Tracker": "https://github.com/yourusername/tactics-rpg/issues",
    },
    
    # Additional metadata
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: X11 Applications",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Games/Entertainment :: Turn Based Strategy",
    ],
)
