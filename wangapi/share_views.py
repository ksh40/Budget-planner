from django.shortcuts import render, get_object_or_404

from food.models import Item, Bundle, PrivateChef
from activities.models import Activity
from eventful.models import Eventful
from punguza.models import Punguza, Joint
from students.models import Students
from recipes.models import Recipe
from thrift.models import ThriftItem
from december.models import DecemberPost

def share_post_view(request, mode, post_type, pk):
    if mode == 'food' and post_type == 'item':
        post = get_object_or_404(Item, pk=pk)
        title = post.name
        place = post.place
        image = post.image

    elif mode == 'food' and post_type == 'bundle':
        post = get_object_or_404(Bundle, pk=pk)
        title = post.title
        place = ''
        image = post.image

    elif mode == 'food' and post_type == 'chef':
        post = get_object_or_404(PrivateChef, pk=pk)
        title = post.name
        place = post.location
        image = post.image

    elif mode == 'activities' and post_type == 'activity':
        post = get_object_or_404(Activity, pk=pk)
        title = post.name
        place = post.location
        image = post.image

    elif mode == 'events' and post_type == 'event':
        post = get_object_or_404(Eventful, pk=pk)
        title = post.name
        place = post.location
        image = post.image
    
    elif mode == 'punguza' and post_type == 'punguza':
        post = get_object_or_404(Punguza, pk=pk)
        title = post.name
        place = post.place
        image = post.image

    elif mode == 'punguza' and post_type == 'joint':
        post = get_object_or_404(Joint, pk=pk)
        title = post.name
        place = post.location
        image = post.image

    elif mode == 'students' and post_type == 'students':
        post = get_object_or_404(Students, pk=pk)
        title = post.name
        place = post.location
        image = post.image

    elif mode == 'recipes' and post_type == 'recipe':
        post = get_object_or_404(Recipe.objects.live(), pk=pk)
        title = post.title
        place = ''
        image = post.image

    elif mode == 'thrift' and post_type == 'item':
        post = get_object_or_404(ThriftItem.objects.live(), pk=pk)
        title = post.name
        place = ''
        image = post.image

    elif mode == 'december' and post_type == 'post':
        post = get_object_or_404(DecemberPost, pk=pk)
        title = post.name
        place = post.location
        image = post.image

    else:
        from django.http import Http404
        raise Http404('Post not found')

    description = f'{title} — KSh {post.price}'
    if place:
        description += f' at {place}'

    if mode == 'thrift':
        description = f'{title} — KSh {post.price}, thrifted by {post.seller.name}'

    if mode == 'recipes':
        description = f'{title} — KSh {post.price} (estimated), a recipe by {post.chef.name}'

    image_url = (
        request.build_absolute_uri(image.url)
        if image
        else request.build_absolute_uri('/static/plan/images/ukopreview.jpg')
    )


    share_url = request.build_absolute_uri()


    destination = {
        'food': '/food/',
        'activities': '/activities/',
        'events': '/eventful/',
        'punguza': '/punguza/',
        'students': '/students/',
        'recipes': '/recipes/',
        'thrift': '/thrift/',
        'december': '/december/',
    }[mode]


    extra = ''
    if mode in ('recipes', 'thrift'):
        extra = f'&focus={post.pk}'
    elif mode == 'punguza' and post_type == 'joint':
        extra = '&type=joints'
    elif mode == 'food' and post_type == 'chef':
        extra = '&type=chef'


    destination_url = (
        request.build_absolute_uri(destination)
        + f'?all=1{extra}#post-{post._meta.label_lower}-{post.pk}'
    )
    return render(request, 'wangapi/share_post.html', {
        'title': title,
        'description': description,
        'image_url': image_url,
        'share_url': share_url,
        'destination_url': destination_url,
    })
