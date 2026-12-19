# IKEA Search Engine

A Python-based search engine developed as part of a university Search Engine Optimisation (SEO) course.

The project retrieves information about IKEA from company documents and a Kaggle product dataset. It indexes documents from a local directory and provides a search interface with relevance-based results and advanced search features.

## Features

- **Multi-format Search:** Supports PDF, Word, Excel, PowerPoint and CSV files.
- **Document Indexing:** Uses Whoosh to index documents and product records.
- **Relevance Ranking:** Implements BM25F to rank search results, with additional importance given to title matches.
- **Text Processing:** Uses stemming and stop-word removal to improve search matching.
- **Spelling Correction:** Suggests alternative queries when no results are found.
- **Advanced Search:** Supports title-only, content-only, combined and exact phrase searches.
- **File Type Filtering:** Filters results by document format.
- **Search History:** Allows users to revisit previous searches.
- **Document Preview:** Displays titles, snippets, file types, relevance scores and highlighted keywords.
- **Document Clustering:** Uses TF-IDF and K-Means to group documents into two clusters.

## Technologies Used

- Python
- Whoosh
- TF-IDF
- K-Means Clustering
- BM25F Ranking
- Kaggle Dataset

## Project Structure

The project uses a local directory containing IKEA company documents and product data, which are processed and indexed by the search engine.

## Project Status

Completed as a university SEO course project.

## Academic Project

Developed as part of a university course focused on Search Engine Optimisation and information retrieval.
