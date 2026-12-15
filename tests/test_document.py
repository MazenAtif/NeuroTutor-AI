import time

from backend.app.core.config import get_settings

from backend.app.services.document_service import (
    DocumentService
)


def main():

    settings = get_settings()

    settings.initialize_directories()

    service = DocumentService(settings)

    print("=" * 60)
    print("NeuroTutor Document Extraction Test")
    print("=" * 60)

    pdf_files = sorted(
        settings.DOCUMENTS_DIR.glob("*.pdf")
    )

    if not pdf_files:

        print("\nNo PDF files found.")

        print(
            "Place a PDF inside:",
            settings.DOCUMENTS_DIR
        )

        return

    for file_path in pdf_files:

        print("\n" + "=" * 60)

        start = time.perf_counter()

        document = service.extract_pdf(file_path)

        duration = time.perf_counter() - start

        print("\nFile Name:", document.file_name)

        print(
            "Document ID:",
            document.document_id
        )

        print("Total Pages:", document.total_pages)

        print(
            "Extracted Pages:",
            document.extracted_pages
        )

        print(
            "Skipped Pages:",
            document.total_pages - document.extracted_pages
        )

        print(
            "Total Characters:",
            document.total_characters
        )

        print(
            f"Extraction Time: {duration:.3f}s"
        )

        # Preview first two pages

        for page in document.pages[:2]:

            print("\n" + "-" * 60)

            print("Page Number:", page.page_number)

            print("Characters:", len(page.text))

            print("\nText Preview:\n")

            print(page.text[:500])

        # Validation

        assert len(document.document_id) == 64

        assert document.extracted_pages > 0

        assert document.total_characters > 0

        assert document.extracted_pages == len(
            document.pages
        )

        assert all(
            page.text.strip()
            for page in document.pages
        )

    print("\n" + "=" * 60)

    print("All document extraction tests passed!")


if __name__ == "__main__":
    main()