
import boto3
import logging

from botocore.exceptions import ClientError
from Ingestion_Task.config import settings

logger = logging.getLogger(__name__)

AWS_REGION = settings.AWS_REGION
S3_BUCKET = settings.S3_SOURCE_BUCKET


def get_s3_client():
    """
    Create an authenticated AWS S3 client.
    Uses credentials configured through AWS CLI.
    """

    return boto3.client(
        "s3",
        region_name=AWS_REGION
    )


def list_s3_objects(prefix):
    """
    List all objects under a specified S3 prefix.
    """

    s3_client = get_s3_client()
    paginator = s3_client.get_paginator("list_objects_v2")

    objects = []

    try:
        for page in paginator.paginate(
            Bucket=S3_BUCKET,
            Prefix=prefix
        ):
            objects.extend(page.get("Contents", []))

        logger.info(
            "Found %s objects under %s",
            len(objects),
            prefix
        )

        return objects

    except ClientError:
        logger.exception("Failed to list S3 objects.")
        raise
