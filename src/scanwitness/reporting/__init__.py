"""HTML and text report generation."""

from .html_report import write_html_report
from .summary import render_summary

__all__ = ["render_summary", "write_html_report"]
