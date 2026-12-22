from rest_framework.pagination import PageNumberPagination


class OptionalPageNumberPagination(PageNumberPagination):
    """Pages only when the client asks with ?page=. Without it the full list is
    returned as before, so small lookups (pickers, dropdowns) keep working.

    Response with ?page=: {"count", "next", "previous", "results"}.
    """

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def paginate_queryset(self, queryset, request, view=None):
        if self.page_query_param not in request.query_params:
            return None
        return super().paginate_queryset(queryset, request, view)


class AlwaysPageNumberPagination(PageNumberPagination):
    """For lists that can grow without bound, such as the activity log."""

    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100
