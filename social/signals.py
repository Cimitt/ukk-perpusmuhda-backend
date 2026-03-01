from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import ReviewLike, ReviewComment, UserFollow, Notification


@receiver(post_save, sender=ReviewLike)
def like_created(sender, instance, created, **kwargs):
    if created:
        # Update like count
        review = instance.review
        review.likes_count = review.likes.count()
        review.save(update_fields=['likes_count'])
        
        # Create notification (don't notify self)
        if instance.user != review.user:
            Notification.objects.create(
                recipient=review.user,
                sender=instance.user,
                notification_type='like',
                review=review
            )


@receiver(post_delete, sender=ReviewLike)
def like_deleted(sender, instance, **kwargs):
    # Update like count
    review = instance.review
    review.likes_count = review.likes.count()
    review.save(update_fields=['likes_count'])


@receiver(post_save, sender=ReviewComment)
def comment_created(sender, instance, created, **kwargs):
    if created:
        # Update comment count
        review = instance.review
        review.comments_count = review.comments.count()
        review.save(update_fields=['comments_count'])
        
        # Create notification
        if instance.parent:
            # Reply to comment
            if instance.user != instance.parent.user:
                Notification.objects.create(
                    recipient=instance.parent.user,
                    sender=instance.user,
                    notification_type='reply',
                    review=review,
                    comment=instance
                )
        else:
            # Comment on review
            if instance.user != review.user:
                Notification.objects.create(
                    recipient=review.user,
                    sender=instance.user,
                    notification_type='comment',
                    review=review,
                    comment=instance
                )


@receiver(post_delete, sender=ReviewComment)
def comment_deleted(sender, instance, **kwargs):
    # Update comment count
    review = instance.review
    review.comments_count = review.comments.count()
    review.save(update_fields=['comments_count'])


@receiver(post_save, sender=UserFollow)
def follow_created(sender, instance, created, **kwargs):
    if created and instance.follower != instance.following:
        Notification.objects.create(
            recipient=instance.following,
            sender=instance.follower,
            notification_type='follow'
        )
