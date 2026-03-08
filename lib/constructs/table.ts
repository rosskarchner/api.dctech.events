import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import { Construct } from 'constructs';

export class WikiEventsTable extends Construct {
  public readonly table: dynamodb.Table;

  constructor(scope: Construct, id: string) {
    super(scope, id);

    this.table = new dynamodb.Table(this, 'Table', {
      tableName: 'WikiEventsTable',
      partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'sk', type: dynamodb.AttributeType.STRING },
      billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,
      removalPolicy: cdk.RemovalPolicy.DESTROY, // For greenfield development
    });

    // GSI1: ByTypeAndDate - All upcoming events
    this.table.addGlobalSecondaryIndex({
      indexName: 'ByTypeAndDate',
      partitionKey: { name: 'entityType', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'startDateTime', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.ALL,
    });

    // GSI2: ByWeek - Events in a specific week
    this.table.addGlobalSecondaryIndex({
      indexName: 'ByWeek',
      partitionKey: { name: 'weekId', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'startDateTime', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.ALL,
    });

    // GSI3: ByGroup - Events for a group
    this.table.addGlobalSecondaryIndex({
      indexName: 'ByGroup',
      partitionKey: { name: 'groupId', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'startDateTime', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.ALL,
    });

    // GSI4: ByCategory - Events and groups by category
    this.table.addGlobalSecondaryIndex({
      indexName: 'ByCategory',
      partitionKey: { name: 'categoryId', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'startDateTime', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.ALL,
    });

    // GSI5: SiteEditLog - Site-wide edit history
    this.table.addGlobalSecondaryIndex({
      indexName: 'SiteEditLog',
      partitionKey: { name: 'editLogPartition', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'editLogSortKey', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.ALL,
    });
  }
}
