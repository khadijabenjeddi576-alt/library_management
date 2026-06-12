{
    'name': 'Library Management',
    'version': '1.0',
    'summary': 'Système de gestion de bibliothèque',
    'category': 'Services/Library',
    'depends': ['base', 'account'],  # ضروري باش تخدم الفاتورة
    'data': [
        'data/rental_sequence.xml',  # هو الأول باش يتكرير السيريال د الكراء
        'security/ir.model.access.csv',
        'views/book_views.xml',
        'views/author_views.xml',
        'views/category_views.xml',
        'views/rental_views.xml',    # الواجهة الجديدة د الكراء
        'views/library_menus.xml',
    ],
    'installable': True,
    'application': True,
}